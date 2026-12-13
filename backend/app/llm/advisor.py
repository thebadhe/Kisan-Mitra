import asyncio
import json
import logging
import re
from typing import Awaitable, Callable
from urllib.parse import urlsplit

from pydantic import ValidationError

from .normalize import clean_answer_fields, clean_text, wrong_script
from .prompts import INDIA_TZ, LANGUAGE_NAMES, build_system_prompt
from .providers import LLMClient
from .schemas import Answer, Source

MODEL = "openai/gpt-oss-120b"
OFFICIAL_SUFFIXES = ("gov.in", "nic.in", "ac.in", "icar.org.in")
logger = logging.getLogger(__name__)


def extract_json(text: str) -> str:
    start, end = text.find("{"), text.rfind("}")
    return text[start:end + 1] if start != -1 and end > start else text


def is_official_domain(url_or_domain: str | None) -> tuple[str | None, bool]:
    if not url_or_domain:
        return None, False
    host = urlsplit(url_or_domain).hostname if "://" in url_or_domain else url_or_domain
    if not host:
        return None, False
    domain = host.lower().strip(".")
    official = any(domain == s or domain.endswith(f".{s}") for s in OFFICIAL_SUFFIXES)
    return domain, official


def register_tool_output(
    name: str,
    raw_out: str,
    registry: dict[str, Source],
    tool_errors: list[str],
) -> str:
    try:
        env = json.loads(raw_out)
    except (ValueError, TypeError):
        if name not in tool_errors:
            tool_errors.append(name)
        return raw_out

    if not isinstance(env, dict):
        return raw_out

    err = env.get("error")
    data = env.get("data")
    is_stale_with_data = isinstance(err, str) and err.startswith("stale_data") and bool(data)
    if err and not is_stale_with_data:
        if name not in tool_errors:
            tool_errors.append(name)
        return raw_out

    if not data:
        return raw_out

    as_of = env.get("as_of_date")

    def add_source(title: str, url: str | None = None, date: str | None = None) -> str:
        ref = f"S{len(registry) + 1}"
        domain, official = is_official_domain(url)
        registry[ref] = Source(
            ref=ref,
            title=title[:200],
            url=url,
            domain=domain,
            date=date,
            official=official,
        )
        return ref

    if name == "web_search" and isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and (item.get("title") or item.get("url")):
                item["ref"] = add_source(
                    item.get("title") or item.get("url") or "Web result",
                    url=item.get("url") or None,
                    date=item.get("date") or None,
                )
    elif name == "read_page" and isinstance(data, dict):
        data["ref"] = add_source(
            data.get("title") or data.get("url") or "Web page",
            url=data.get("url") or None,
            date=as_of,
        )
    elif name == "get_weather" and isinstance(data, dict):
        data["ref"] = add_source("Open-Meteo", url="https://open-meteo.com", date=as_of)
    elif name == "get_scheme_info" and isinstance(data, dict):
        if isinstance(data.get("schemes"), list):
            for item in data["schemes"][:3]:
                if isinstance(item, dict) and item.get("official_url"):
                    item["ref"] = add_source(
                        f"{item.get('scheme') or 'Government scheme'} - official portal",
                        url=item.get("official_url"),
                        date=as_of,
                    )
        else:
            data["ref"] = add_source(
                f"{data.get('scheme') or 'Government scheme'} - official portal",
                url=data.get("official_url") or None,
                date=as_of,
            )
    elif name == "get_mandi_prices" and isinstance(data, list):
        first = data[0] if isinstance(data[0], dict) else {}
        if first.get("url"):
            for item in data:
                if isinstance(item, dict) and (item.get("title") or item.get("url")):
                    item["ref"] = add_source(
                        item.get("title") or item.get("url") or "Mandi price report",
                        url=item.get("url") or None,
                        date=item.get("date") or as_of,
                    )
        else:
            market = first.get("market")
            title = f"Agmarknet (data.gov.in) - {market}" if market else "Agmarknet (data.gov.in)"
            env["ref"] = add_source(title, url="https://data.gov.in", date=as_of)
        if isinstance(env.get("mandi_insight"), dict) and env["mandi_insight"].get("msp_inr"):
            env["msp_ref"] = add_source("PIB CCEA Minimum Support Prices (MSP)", url="https://pib.gov.in", date="2026-09-30")

    return json.dumps(env, ensure_ascii=False)


def last_reply_was_question(history) -> bool:
    for item in reversed(list(history)):
        if item.get("role") == "assistant":
            text = (item.get("content") or "").strip()
            return text.endswith("?")
    return False


def resolve_sources(source_refs: list[str], registry: dict[str, Source]) -> list[Source]:
    out: list[Source] = []
    seen: set[str] = set()
    for ref in source_refs:
        if ref in registry and ref not in seen:
            seen.add(ref)
            out.append(registry[ref])
    return out


FALLBACK_HEADLINES = {
    "mr": "सध्या संपूर्ण उत्तर तयार करता आले नाही. कृपया पुन्हा प्रयत्न करा.",
    "hi": "अभी पूरा उत्तर तैयार नहीं हो सका। कृपया फिर से प्रयास करें।",
    "en": "I could not prepare the full answer right now. Please try again.",
}


def _trim_words(text: str, limit: int) -> str:
    s = clean_text(text).strip()
    if len(s) <= limit:
        return s
    cut = s[:limit].rsplit(" ", 1)[0].strip()
    return cut if len(cut) >= limit // 2 else s[:limit].strip()


def _coerce_answer_dict(data: dict, voice_lang: str, mode: str) -> Answer | None:
    if not isinstance(data, dict):
        return None
    max_headline = 300 if mode == "detail" else 220
    max_explanation = 700 if mode == "detail" else 480
    max_steps = 8 if mode == "detail" else 4
    headline = _trim_words(str(data.get("headline") or ""), max_headline)
    if not headline or headline.startswith("{"):
        return None
    explanation = _trim_words(str(data.get("explanation") or ""), max_explanation) or None
    raw_steps = data.get("steps") if isinstance(data.get("steps"), list) else []
    steps = [_trim_words(str(s), 220) for s in raw_steps if clean_text(str(s)).strip()][:max_steps]
    raw_kind = str(data.get("kind") or "answer")
    kind = raw_kind if raw_kind in {"chat", "answer", "advice", "clarify"} else ("advice" if steps else "answer")
    if mode == "detail" and kind == "chat":
        kind = "advice" if steps else "answer"
    question = _trim_words(str(data.get("question") or ""), 140) or None
    context_note = _trim_words(str(data.get("context_note") or ""), 160) or None
    raw_refs = data.get("source_refs") if isinstance(data.get("source_refs"), list) else []
    source_refs = [str(r).strip() for r in raw_refs if str(r).strip()][:3]
    raw_fups = data.get("follow_ups") if isinstance(data.get("follow_ups"), list) else []
    follow_ups = [_trim_words(str(f), 80) for f in raw_fups if clean_text(str(f)).strip()][:3]
    lang = str(data.get("language") or voice_lang)
    if lang not in LANGUAGE_NAMES:
        lang = voice_lang if voice_lang in LANGUAGE_NAMES else "en"
    needs_expert = bool(data.get("needs_expert", False))

    if kind == "chat":
        explanation, steps, source_refs, follow_ups, question, context_note, needs_expert = None, [], [], [], None, None, False
    elif kind == "clarify":
        steps = steps[:2]
        if not question:
            kind = "advice" if steps else "answer"
    elif kind == "advice" and not steps:
        kind = "answer"

    try:
        return Answer.model_validate(
            {
                "kind": kind,
                "headline": headline,
                "explanation": explanation,
                "steps": steps,
                "question": question,
                "context_note": context_note,
                "source_refs": source_refs,
                "follow_ups": follow_ups,
                "needs_expert": needs_expert,
                "language": lang,
            },
            context={"mode": mode},
        )
    except ValidationError:
        return None


def _salvage_truncated_json(raw: str, voice_lang: str, mode: str) -> Answer | None:
    snippet = extract_json(raw)
    try:
        parsed = json.loads(snippet)
        coerced = _coerce_answer_dict(parsed, voice_lang, mode)
        if coerced:
            return coerced
    except ValueError:
        pass

    hm = re.search(r'"headline"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    if not hm:
        return None
    try:
        headline = json.loads(f'"{hm.group(1)}"')
    except ValueError:
        headline = hm.group(1)

    explanation = None
    em = re.search(r'"explanation"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
    if em:
        try:
            explanation = json.loads(f'"{em.group(1)}"')
        except ValueError:
            explanation = em.group(1)

    steps: list[str] = []
    sm = re.search(r'"steps"\s*:\s*\[(.*)', raw, re.S)
    if sm:
        steps_part = sm.group(1).split("]", 1)[0]
        for item_match in re.finditer(r'"((?:[^"\\]|\\.)*)"', steps_part):
            try:
                val = json.loads(f'"{item_match.group(1)}"')
            except ValueError:
                val = item_match.group(1)
            if val.strip():
                steps.append(val.strip())

    return _coerce_answer_dict(
        {
            "kind": "advice" if steps else "answer",
            "headline": headline,
            "explanation": explanation,
            "steps": steps,
            "language": voice_lang,
        },
        voice_lang,
        mode,
    )


async def parse_answer(
    text: str,
    voice_lang: str,
    ask_again: Callable[[str], Awaitable[str]],
    *,
    mode: str = "normal",
) -> Answer:
    raw = text or ""
    ctx = {"mode": mode}
    try:
        return Answer.model_validate_json(extract_json(raw), context=ctx)
    except ValidationError as err:
        salvaged = _salvage_truncated_json(raw, voice_lang, mode)
        if salvaged and (salvaged.steps or salvaged.kind in {"chat", "answer"}):
            return salvaged
        fixed = await ask_again(
            f"Your JSON was invalid: {str(err.errors())[:700]}. Return only the corrected JSON object."
        )
        try:
            return Answer.model_validate_json(extract_json(fixed), context=ctx)
        except ValidationError:
            for candidate in (fixed, raw):
                coerced = _salvage_truncated_json(candidate, voice_lang, mode)
                if coerced:
                    return coerced
            stripped = clean_text(raw).strip()
            if not stripped or stripped.startswith("{") or '"headline"' in stripped or '"kind"' in stripped:
                fallback_msg = FALLBACK_HEADLINES.get(voice_lang, FALLBACK_HEADLINES["en"])
            else:
                fallback_msg = stripped[:220]
            return Answer(
                kind="answer",
                headline=fallback_msg,
                steps=[],
                language=voice_lang if voice_lang in LANGUAGE_NAMES else "en",
            )


class Advisor:
    def __init__(self, client: LLMClient):
        self.client = client

    async def close(self):
        await self.client.close()

    async def run(
        self,
        question: str,
        *,
        voice_lang: str = "mr",
        profile: dict | None = None,
        farmer_name: str | None = None,
        mode: str = "normal",
        history: list[dict] = (),
        observation: dict | None = None,
        tools: list[dict] = (),
        run_tool: Callable[[str, str], Awaitable[str]] | None = None,
        on_tool: Callable[[str, str], Awaitable[None]] | None = None,
        live_feed=None,
        out_meta: dict | None = None,
    ) -> tuple[Answer, list[Source], list[str], list[str]]:
        active_tools = list(tools) if (tools and run_tool) else []
        system_prompt = build_system_prompt(
            voice_lang, profile, farmer_name=farmer_name, mode=mode, has_tools=bool(active_tools)
        )
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history[-6:])
        user_text = question
        if observation:
            user_text = f"{question}\n\n[Plant photo observation JSON: {json.dumps(observation)}]"
        messages.append({"role": "user", "content": user_text})

        tools_used: list[str] = []
        registry: dict[str, Source] = {}
        tool_errors: list[str] = []

        base_messages = list(messages)
        msg = None

        async def _exec_tool_call(call):
            name = call.function.name
            if on_tool:
                await on_tool(name, "started")
            try:
                async with asyncio.timeout(10):
                    raw_out = await run_tool(name, call.function.arguments)
            except TimeoutError:
                raw_out = json.dumps({"data": None, "source": name, "error": "tool_timeout"})
            except Exception as exc:
                raw_out = json.dumps({"data": None, "source": name, "error": str(exc)[:160] or type(exc).__name__})
            finally:
                if on_tool:
                    await on_tool(name, "finished")
            return call, name, raw_out

        try:
            async with asyncio.timeout(28):
                if active_tools:
                    for _ in range(2):
                        msg = await self.client.chat(messages, tools=active_tools)
                        calls = msg.tool_calls or []
                        if not calls:
                            break
                        messages.append(msg.model_dump(exclude_none=True))
                        results = await asyncio.gather(*(_exec_tool_call(c) for c in calls))
                        for call, name, raw_out in results:
                            if name not in tools_used:
                                tools_used.append(name)
                            tagged_out = register_tool_output(name, raw_out, registry, tool_errors)
                            if name == "get_mandi_prices" and out_meta is not None:
                                try:
                                    m_parsed = json.loads(tagged_out)
                                    if m_parsed.get("mandi_insight") and "mandi_insight" not in out_meta:
                                        out_meta["mandi_insight"] = m_parsed["mandi_insight"]
                                except ValueError:
                                    pass
                            elif name == "get_scheme_info" and out_meta is not None:
                                try:
                                    s_parsed = json.loads(tagged_out)
                                    sid = (s_parsed.get("data") or {}).get("id")
                                    if sid and sid != "all" and "scheme_id" not in out_meta:
                                        out_meta["scheme_id"] = sid
                                except (ValueError, AttributeError):
                                    pass
                            messages.append({"role": "tool", "tool_call_id": call.id, "content": tagged_out})
                    if msg and msg.tool_calls:
                        msg = await self.client.chat(messages)
                else:
                    msg = await self.client.chat(messages)
        except Exception as exc:
            logger.warning("Advisor primary chat failed (%s: %s); retrying direct tool-free chat", type(exc).__name__, exc)
            messages = list(base_messages)
            messages[0] = {
                "role": "system",
                "content": build_system_prompt(
                    voice_lang, profile, farmer_name=farmer_name, mode=mode, has_tools=False
                ),
            }
            async with asyncio.timeout(15):
                msg = await self.client.chat(messages)

        async with asyncio.timeout(15):
            async def repair(prompt: str) -> str:
                messages.append({"role": "user", "content": prompt})
                return (await self.client.chat(messages)).content or ""

            ans = await parse_answer(msg.content or "", voice_lang, repair, mode=mode)
            if ans.kind == "clarify" and last_reply_was_question(history):
                retry = await repair(
                    "You already asked the farmer a question in your previous reply. Do NOT ask again. "
                    "Give a direct, useful answer now (kind advice or answer) with concrete named options "
                    "for the current season and the farmer's region, stating any assumption briefly. Return only the JSON object."
                )
                retried = await parse_answer(retry, voice_lang, repair, mode=mode)
                if retried.kind != "clarify":
                    ans = retried
            if wrong_script(ans.headline, ans.language):
                repaired = await repair(
                    f"Reply ONLY in {LANGUAGE_NAMES.get(ans.language, ans.language)} script and return the JSON object."
                )
                ans = await parse_answer(repaired, ans.language, repair, mode=mode)

        ans = clean_answer_fields(ans)
        sources = resolve_sources(ans.source_refs, registry)
        return ans, sources, tool_errors, tools_used
