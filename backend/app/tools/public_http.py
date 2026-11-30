import asyncio
import json
import ipaddress
import socket
from urllib.parse import urlsplit

import httpx

from .registry import ToolFailure

AGRICULTURE_DOMAINS = frozenset({
    "icar.gov.in", "agriculture.gov.in", "agriwelfare.gov.in", "data.gov.in", "mausam.imd.gov.in",
    "pib.gov.in", "agmarknet.gov.in", "enam.gov.in", "soilhealth.dac.gov.in", "krishi.maharashtra.gov.in",
    "mpkv.ac.in", "pdkv.ac.in", "tnau.ac.in", "uasbangalore.edu.in",
})
SCHEME_DOMAINS = frozenset({"myscheme.gov.in", "pmkisan.gov.in", "pmfby.gov.in", "agriwelfare.gov.in",
                            "agriculture.gov.in", "pib.gov.in", "krishi.maharashtra.gov.in"})


def official_host(host: str, domains: frozenset[str]) -> bool:
    return any(host == domain or host.endswith("." + domain) for domain in domains)


def safe_url(value: str, domains: frozenset[str]) -> httpx.URL:
    try:
        parsed = urlsplit(value)
        address = httpx.URL(value)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or parsed.port not in {None, 443}
                or address.host != parsed.hostname or not official_host(address.host, domains)
                or any(ord(char) < 32 or char == "\\" for char in value) or len(value) > 900):
            raise ToolFailure("blocked_destination")
        return address.copy_with(fragment=None)
    except ValueError as exc:
        raise ToolFailure("blocked_destination") from exc


async def public_ip(host: str) -> str:
    records = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses = [ipaddress.ip_address(record[4][0]) for record in records]
    if not addresses or any(not addr.is_global or addr.is_multicast or addr.is_reserved for addr in addresses):
        raise ToolFailure("blocked_destination")
    return str(min(addresses, key=lambda addr: addr.version))


class PublicHTTP:
    def __init__(self):
        # IP pinning and TLS verification use the official host. Pooling across distinct SNI hosts is disabled.
        self.client = httpx.AsyncClient(
            trust_env=False, timeout=httpx.Timeout(3.5, connect=2.5),
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=0),
            headers={"User-Agent": "KisanMitra/1.0 (public agricultural information)"},
        )
        self.slots = asyncio.Semaphore(6)

    async def get(self, url, domains, *, params=None, redirects=0, max_bytes=160_000):
        target = safe_url(url, domains)
        for _ in range(redirects + 1):
            host = target.host
            async with self.slots:
                ip = await public_ip(host)
                async with self.client.stream(
                    "GET", target.copy_with(host=ip), params=params, headers={"Host": host},
                    extensions={"sni_hostname": host}, follow_redirects=False,
                ) as response:
                    if response.is_redirect:
                        if not redirects or params or not response.headers.get("location"):
                            raise ToolFailure("blocked_destination")
                        target = safe_url(str(target.join(response.headers["location"])), domains)
                        continue
                    if response.status_code == 429:
                        raise ToolFailure("rate_limited")
                    response.raise_for_status()
                    content = bytearray()
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        if len(content) + len(chunk) > max_bytes:
                            # Official HTML pages can be large. Consume a bounded prefix for verification.
                            if redirects:
                                content.extend(chunk[:max_bytes - len(content)])
                                break
                            raise ToolFailure("invalid_response")
                        content.extend(chunk)
                    return bytes(content), response.headers.get("content-type", ""), str(target)
        raise ToolFailure("blocked_destination")

    async def close(self):
        await self.client.aclose()


async def get_json(http, url, host, params):
    data, _, _ = await http.get(url, frozenset({host}), params=params)
    value = json.loads(data)
    if not isinstance(value, dict) or value.get("error") is True:
        raise ToolFailure("invalid_response")
    return value
