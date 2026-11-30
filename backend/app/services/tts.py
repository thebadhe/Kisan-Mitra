import asyncio
import base64
import binascii
import json
from typing import Annotated

import httpx
from gtts import gTTS
from pydantic import BaseModel, StringConstraints

from ..schemas import Language

GOOGLE_TTS_URL = "https://translate.google.com/_/TranslateWebserverUi/data/batchexecute"
MAX_RESPONSE_BYTES = 1_000_000


class SpeechRequest(BaseModel):
    language: Language
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1800)]


class SynthesisUnavailable(Exception):
    pass


def audio_from_rpc(response: bytes) -> bytes:
    # Google returns an XSSI prefix followed by one or more JSON records.
    for line in response.splitlines():
        if not line.startswith(b"[["):
            continue
        for record in json.loads(line):
            if isinstance(record, list) and len(record) > 2 and record[:2] == ["wrb.fr", gTTS.GOOGLE_TTS_RPC]:
                payload = json.loads(record[2])
                if isinstance(payload, list) and payload and isinstance(payload[0], str):
                    audio = base64.b64decode(payload[0], validate=True)
                    if audio.startswith(b"ID3") or (len(audio) >= 2 and audio[0] == 0xFF and audio[1] & 0xE0 == 0xE0):
                        return audio
    raise SynthesisUnavailable()


class GoogleSpeech:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=6.0, follow_redirects=False)
        self.slots = asyncio.Semaphore(2)

    async def close(self):
        await self.client.aclose()

    async def _audio_chunk(self, body: str) -> bytes:
        # Use gTTS to prepare the RPC and HTTPX to keep TLS verification enabled.
        async with self.client.stream("POST", GOOGLE_TTS_URL, headers=gTTS.GOOGLE_TTS_HEADERS,
                                      content=body) as response:
            response.raise_for_status()
            data = bytearray()
            async for chunk in response.aiter_bytes():
                if len(data) + len(chunk) > MAX_RESPONSE_BYTES:
                    raise SynthesisUnavailable()
                data.extend(chunk)
        return audio_from_rpc(data)

    async def synthesize(self, request: SpeechRequest) -> bytes:
        try:
            bodies = gTTS(request.text, lang=request.language, lang_check=False).get_bodies()
            async with asyncio.timeout(18), self.slots:
                parts = [await self._audio_chunk(body) for body in bodies]
            return b"".join(parts)
        except (httpx.HTTPError, TimeoutError, AssertionError, ValueError, TypeError, binascii.Error) as exc:
            raise SynthesisUnavailable() from exc
