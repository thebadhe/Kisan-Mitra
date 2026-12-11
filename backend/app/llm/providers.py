import json
import logging

import httpx

from .schemas import AssistantMessage

logger = logging.getLogger(__name__)

GROQ_BASE = "https://api.groq.com/openai/v1/"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai/"


class LLMProviderError(Exception):
    pass


def _salvage_phantom_answer_tool(resp: httpx.Response) -> AssistantMessage | None:
    """Recover when gpt-oss Harmony wraps its final Answer JSON inside a phantom 'answer'/'json' tool call."""
    try:
        fg_raw = (resp.json().get("error") or {}).get("failed_generation") or ""
        fg = json.loads(fg_raw)
    except (ValueError, TypeError, AttributeError):
        return None
    if not isinstance(fg, dict):
        return None
    tname = str(fg.get("name") or "").strip().lower()
    args = fg.get("arguments")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = None
    if tname in {"answer", "json", "response", "final_answer"} and isinstance(args, dict) and args.get("headline"):
        return AssistantMessage(role="assistant", content=json.dumps(args, ensure_ascii=False))
    return None


class LLMClient:
    def __init__(self, groq_key: str, text_model: str, fallback_key: str = "", fallback_model: str = "gemini-flash-latest"):
        self.groq_key = groq_key.strip()
        self.text_model = text_model
        self.fallback_key = fallback_key.strip()
        self.fallback_model = fallback_model
        self._groq = httpx.AsyncClient(
            base_url=GROQ_BASE, timeout=12,
            headers={"Authorization": f"Bearer {self.groq_key}"},
        ) if self.groq_key else None
        self._gemini = httpx.AsyncClient(
            base_url=GEMINI_BASE, timeout=15,
            headers={"Authorization": f"Bearer {self.fallback_key}"},
        ) if self.fallback_key else None

    async def close(self):
        if self._groq:
            await self._groq.aclose()
        if self._gemini:
            await self._gemini.aclose()

    async def chat(self, messages: list[dict], *, tools: list[dict] = ()) -> AssistantMessage:
        providers = []
        if self._groq:
            providers.append(("groq", self._groq, self.text_model, True))
        if self._gemini:
            providers.append(("gemini", self._gemini, self.fallback_model, False))
            if self.fallback_model != "gemini-flash-lite-latest":
                providers.append(("gemini-lite", self._gemini, "gemini-flash-lite-latest", False))
        if not providers:
            raise LLMProviderError("No LLM provider configured")

        last_err = None
        for name, client, model, is_groq in providers:
            req_messages = messages
            if not is_groq and any(m.get("role") == "tool" or m.get("tool_calls") for m in messages):
                # Gemini rejects tool_calls from other providers that lack thought_signature.
                req_messages = [
                    {"role": "user", "content": f"Tool output ({m.get('tool_call_id', 'tool')}): {m.get('content', '')}"}
                    if m.get("role") == "tool" else m
                    for m in messages if not m.get("tool_calls")
                ]
            payload = {
                "model": model,
                "messages": req_messages,
                "temperature": 0.3,
                "max_tokens": 1500 if is_groq else 2800,
            }
            if is_groq:
                payload["reasoning_effort"] = "low"
            if tools:
                payload.update(tools=tools, tool_choice="auto")
            try:
                resp = await client.post("chat/completions", json=payload)
                if is_groq and resp.status_code == 400 and "tool_use_failed" in resp.text:
                    salvaged = _salvage_phantom_answer_tool(resp)
                    if salvaged is not None:
                        return salvaged
                resp.raise_for_status()
                choice = resp.json()["choices"][0]
                if choice.get("finish_reason") == "length":
                    raise ValueError("LLM response truncated at max_tokens")
                return AssistantMessage.model_validate(choice["message"])
            except httpx.HTTPStatusError as exc:
                logger.warning("LLM provider %s failed (%s): %s", name, exc.response.status_code, exc.response.text[:300])
                last_err = exc
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                logger.warning("LLM provider %s failed (%s)", name, type(exc).__name__)
                last_err = exc
        raise LLMProviderError(f"All LLM providers failed: {last_err}") from last_err
