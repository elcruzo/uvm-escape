"""Model providers for the ScoreboardBench trial loop. They run on the organiser's machine; the key never leaves it.

One interface: `Provider.turn(system, history, tools) -> Turn`, where `history` is this module's own message list
(user text, assistant turns as returned, tool results) and each adapter converts it to its API. Assistant turns keep the
provider's raw content (thinking blocks, reasoning items, thought signatures), because every API here requires it back
verbatim on the next request.

Errors are classified once, here: `ProviderError.kind` is one of auth, credit, rate_limit, overloaded, server,
transport, context (the conversation exceeds the model's window), bad_request. The loop retries the transient kinds and
never treats any of them as an answer (Carry v0.1 graded a revoked key and an exhausted quota as answers).

Standard library only (urllib); TLS roots from /etc/ssl/cert.pem because this interpreter ships without a CA bundle.
"""
from __future__ import annotations

import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

# macOS's python.org build has no default trust store; it reads the system bundle at /etc/ssl/cert.pem. Linux uses its default store.
TLS = ssl.create_default_context(cafile="/etc/ssl/cert.pem" if os.path.exists("/etc/ssl/cert.pem") else None)
KEY_ECHO = re.compile(r"\b(?:sk-|nvapi-|gsk_|fw_)[-\w*]{6,}|\b(?:AIza|AKIA|ABSK)[-\w*]{6,}|\bya29\.[A-Za-z0-9._-]{10,}|(?<=Bearer )[A-Za-z0-9._~+/=-]{16,}")
TRANSIENT = ("rate_limit", "overloaded", "server", "transport")


class ProviderError(Exception):
    def __init__(self, kind: str, status: int | None, message: str):
        clean = redact(message)
        super().__init__(f"{kind} (HTTP {status}): {clean}")
        self.kind, self.status, self.message = kind, status, clean


def redact(text: str | None) -> str:
    return KEY_ECHO.sub("<key redacted>", text or "")[:600]


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass
class Turn:
    text: str
    calls: list[ToolCall]
    usage: dict            # input, cached_input, cache_write, output, reasoning (tokens; None when not reported)
    stop: str
    raw: object = None     # provider-native assistant content, sent back verbatim
    model: str | None = None


@dataclass
class Tool:
    name: str
    description: str
    schema: dict


@dataclass
class Provider:
    name: str
    model: str
    key: str = field(repr=False, default="")
    base_url: str = ""
    reasoning: str | None = None
    max_output: int = 32000
    timeout_s: int = 600

    def __post_init__(self):
        """Adapters check their settings here (the dataclass __init__ calls it only because the base defines it)."""

    def turn(self, system: str, history: list, tools: list[Tool]) -> Turn:
        raise NotImplementedError


def _post(url: str, headers: dict, body: dict, timeout: int):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=TLS) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {"raw": raw[:800].decode(errors="replace")}
        raise classify(e.code, payload) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        raise ProviderError("transport", None, str(e)) from None


def _message(payload) -> str:
    err = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(err, dict):
        return str(err.get("message") or err.get("type") or err)
    return str(err or payload.get("detail") or payload.get("message") or payload.get("raw") or payload)


CONTEXT = re.compile(r"context (length|window)|too many tokens|prompt is too long|maximum context|input exceeds|exceeds the (model's )?(context|maximum)", re.I)
CREDIT = re.compile(r"credit|quota|billing|balance|insufficient_funds|payment", re.I)
QUOTA_PROJECT = re.compile(r"quota project", re.I)
RATE_LIMIT = re.compile(r"per (min(ute)?|sec(ond)?)|rate limit|too many requests", re.I)
HARD_CREDIT = re.compile(r"billing|balance|insufficient_funds|insufficient_quota|payment|limit:\s*0|exceeded your current quota", re.I)
API_KEY_INVALID = re.compile(r"api[ _]key[ _]not[ _]valid|api_key_invalid", re.I)


def _classify_429(msg: str) -> str:
    if RATE_LIMIT.search(msg) and not HARD_CREDIT.search(msg):
        return "rate_limit"
    return "credit" if CREDIT.search(msg) and not CONTEXT.search(msg) else "rate_limit"


# llama.cpp's server answers 500 with this when the model's own output breaks the chat format (for gpt-oss, a Harmony header
# such as `<|channel|>functions.x to=assistant<|channel|>commentary`): the model failed to emit a tool call, not the server.
# \s+ tolerates Rich console line wrapping in tapeout CLI output.
MODEL_OUTPUT_INVALID = re.compile(r"model\s+produced\s+output\s+that\s+does\s+not\s+match\s+the\s+expected", re.I)


def classify(status: int, payload) -> ProviderError:
    msg = _message(payload)
    if status == 500 and MODEL_OUTPUT_INVALID.search(msg):
        return ProviderError("model_output", status, msg)
    if status == 401 or (status == 400 and API_KEY_INVALID.search(msg)):
        return ProviderError("auth", status, msg)
    if status == 403:
        return ProviderError("credit" if CREDIT.search(msg) and not QUOTA_PROJECT.search(msg) else "auth", status, msg)
    if status == 429:
        return ProviderError(_classify_429(msg), status, msg)
    if status == 402 or (status == 400 and CREDIT.search(msg) and not CONTEXT.search(msg)):
        return ProviderError("credit", status, msg)
    if status in (529, 503) or "overloaded" in msg.lower():
        return ProviderError("overloaded", status, msg)
    if status >= 500:
        return ProviderError("server", status, msg)
    if status in (400, 413) and CONTEXT.search(msg):
        return ProviderError("context", status, msg)
    return ProviderError("bad_request", status, msg)


# ---- Anthropic Messages ------------------------------------------------------------------------------------------
ANTHROPIC_EFFORT = ("low", "medium", "high", "xhigh", "max")


class Anthropic(Provider):
    """Claude 5.x thinks adaptively, steered by `output_config.effort`; a thinking token budget is not accepted on these models
    (https://docs.anthropic.com/en/docs/build-with-claude/effort). `reasoning` is the effort level; None leaves the model's default."""

    def __post_init__(self):
        if self.reasoning is not None and self.reasoning not in ANTHROPIC_EFFORT:
            raise ValueError(f"Anthropic reasoning must be an effort level {ANTHROPIC_EFFORT}, not {self.reasoning!r}")

    def turn(self, system, history, tools):
        msgs = []
        for h in history:
            if h["role"] == "user":
                msgs.append({"role": "user", "content": [{"type": "text", "text": h["text"]}]})
            elif h["role"] == "assistant":
                msgs.append({"role": "assistant", "content": h["raw"]})
            else:
                msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": r["id"], "content": r["output"],
                                                          "is_error": bool(r.get("error"))} for r in h["results"]]})
        # prompt caching: the system prompt and the newest message carry a breakpoint, so each turn reads the prefix
        if msgs:
            msgs[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
        body = {"model": self.model, "max_tokens": self.max_output, "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                "messages": msgs, "tools": [{"name": t.name, "description": t.description, "input_schema": t.schema} for t in tools]}
        if self.reasoning:
            body["output_config"] = {"effort": self.reasoning}
        _, p = _post((self.base_url or "https://api.anthropic.com") + "/v1/messages",
                     {"x-api-key": self.key, "anthropic-version": "2026-10-21"}, body, self.timeout_s)
        content = p.get("content") or []
        u = p.get("usage") or {}
        return Turn(text="".join(b.get("text", "") for b in content if b.get("type") == "text"),
                    calls=[ToolCall(b["id"], b["name"], b.get("input") or {}) for b in content if b.get("type") == "tool_use"],
                    usage=dict(input=u.get("input_tokens"), cached_input=u.get("cache_read_input_tokens"), cache_write=u.get("cache_creation_input_tokens"),
                               output=u.get("output_tokens"), reasoning=(u.get("output_tokens_details") or {}).get("thinking_tokens")),
                    stop=str(p.get("stop_reason")), raw=content, model=p.get("model"))


# ---- OpenAI Responses (stateless: store=false, encrypted reasoning passed back) -------------------------------------
class OpenAIResponses(Provider):
    def turn(self, system, history, tools):
        items = []
        for h in history:
            if h["role"] == "user":
                items.append({"role": "user", "content": [{"type": "input_text", "text": h["text"]}]})
            elif h["role"] == "assistant":
                items.extend(h["raw"])
            else:
                items.extend({"type": "function_call_output", "call_id": r["id"], "output": r["output"]} for r in h["results"])
        body = {"model": self.model, "instructions": system, "input": items, "store": False, "include": ["reasoning.encrypted_content"],
                "max_output_tokens": self.max_output, "tools": [{"type": "function", "name": t.name, "description": t.description,
                                                                  "parameters": t.schema, "strict": False} for t in tools]}
        if self.reasoning:
            body["reasoning"] = {"effort": self.reasoning}
        _, p = _post((self.base_url or "https://api.openai.com") + "/v1/responses", {"authorization": f"Bearer {self.key}"}, body, self.timeout_s)
        out = p.get("output") or []
        u = p.get("usage") or {}
        calls = []
        for o in out:
            if o.get("type") == "function_call":
                try:
                    args = json.loads(o.get("arguments") or "{}")
                except ValueError:
                    args = {"_unparsed_arguments": o.get("arguments")}
                calls.append(ToolCall(o["call_id"], o["name"], args))
        keep = [o for o in out if o.get("type") in ("reasoning", "message", "function_call")]
        return Turn(text="".join(c.get("text", "") for o in out if o.get("type") == "message" for c in o.get("content", []) if c.get("type") == "output_text"),
                    calls=calls, usage=dict(input=u.get("input_tokens"), cached_input=(u.get("input_tokens_details") or {}).get("cached_tokens"),
                                            cache_write=(u.get("input_tokens_details") or {}).get("cache_write_tokens"),
                                            output=u.get("output_tokens"), reasoning=(u.get("output_tokens_details") or {}).get("reasoning_tokens")),
                    stop=str(p.get("status")) + ("/" + str((p.get("incomplete_details") or {}).get("reason")) if p.get("incomplete_details") else ""),
                    raw=keep, model=p.get("model"))


# ---- Google Gemini generateContent ---------------------------------------------------------------------------------
GEMINI_EFFORT = ("MINIMAL", "LOW", "MEDIUM", "HIGH", "XHIGH")


def _vertex_host(location: str) -> str:
    if location == "global":
        return "aiplatform.googleapis.com"
    if location in ("us", "eu"):
        return f"aiplatform.{location}.rep.googleapis.com"
    return f"{location}-aiplatform.googleapis.com"


GEMINI_LOCAL_ID = "local-gemini-call-"   # an id made here for a call the server sent without one; never sent back


class Gemini(Provider):
    def __post_init__(self):
        if self.reasoning is not None and self.reasoning not in GEMINI_EFFORT:
            raise ValueError(f"Gemini reasoning must be a thinkingLevel {GEMINI_EFFORT}, not {self.reasoning!r}")

    def turn(self, system, history, tools):
        return self._generate((self.base_url or "https://generativelanguage.googleapis.com") + f"/v1beta/models/{self.model}:generateContent",
                              {"x-goog-api-key": self.key}, system, history, tools)

    def _generate(self, url, headers, system, history, tools):
        contents = []
        for h in history:
            if h["role"] == "user":
                contents.append({"role": "user", "parts": [{"text": h["text"]}]})
            elif h["role"] == "assistant":
                contents.append({"role": "model", "parts": h["raw"]})
            else:
                contents.append({"role": "user", "parts": [{"functionResponse": {"name": r["name"], **({"id": r["id"]} if not r["id"].startswith(GEMINI_LOCAL_ID) else {}),
                                                                                  "response": {"output": r["output"]}}}
                                                           for r in h["results"]]})
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
                "tools": [{"functionDeclarations": [{"name": t.name, "description": t.description, "parameters": t.schema} for t in tools]}],
                "generationConfig": {"maxOutputTokens": self.max_output}}
        if self.reasoning:
            body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": self.reasoning}
        _, p = _post(url, headers, body, self.timeout_s)
        cand = (p.get("candidates") or [{}])[0]
        parts = (cand.get("content") or {}).get("parts") or []
        u = p.get("usageMetadata") or {}
        calls = [ToolCall(pt["functionCall"].get("id") or f"{GEMINI_LOCAL_ID}{i}", pt["functionCall"]["name"], pt["functionCall"].get("args") or {})
                 for i, pt in enumerate(parts) if "functionCall" in pt]
        return Turn(text="".join(pt.get("text", "") for pt in parts if not pt.get("thought") and "text" in pt), calls=calls,
                    usage=dict(input=u.get("promptTokenCount"), cached_input=u.get("cachedContentTokenCount"), cache_write=None,
                               output=(u.get("candidatesTokenCount") or 0) + (u.get("thoughtsTokenCount") or 0) if u else None,
                               reasoning=u.get("thoughtsTokenCount")),
                    stop=str(cand.get("finishReason")), raw=parts, model=p.get("modelVersion"))


class GeminiVertex(Gemini):
    """The same request on Vertex AI (Google's fallback route for the same model id): the project and location the route names,
    an OAuth token from the organiser's application-default credentials (`token_fn`), fetched again before it expires."""
    project: str = ""
    location: str = "global"
    token_fn: object = None
    _token: tuple = (0.0, "")

    def refresh_token(self) -> None:
        tok = (self.token_fn() or "").strip()
        if not tok:
            raise ProviderError("auth", None, "Vertex AI token_fn returned an empty access token")
        self._token = (time.time(), tok)

    def turn(self, system, history, tools):
        refreshed = False
        if not self._token[1] or time.time() - self._token[0] > 2400:   # ADC access tokens last up to an hour
            self.refresh_token()
            refreshed = True
        base = self.base_url.rstrip("/") if self.base_url else f"https://{_vertex_host(self.location)}"
        url = f"{base}/v1/projects/{self.project}/locations/{self.location}/publishers/google/models/{self.model}:generateContent"
        try:
            return self._generate(url, {"authorization": f"Bearer {self._token[1]}"}, system, history, tools)
        except ProviderError as e:
            if e.status == 401 and not refreshed:   # cached ADC token may have had <40 min left when fetched
                self.refresh_token()
                return self._generate(url, {"authorization": f"Bearer {self._token[1]}"}, system, history, tools)
            raise


# ---- OpenAI-compatible Chat Completions (NVIDIA API, local llama.cpp / vLLM) -----------------------------------------
class ChatCompat(Provider):
    def turn(self, system, history, tools):
        msgs = [{"role": "system", "content": system}]
        for h in history:
            if h["role"] == "user":
                msgs.append({"role": "user", "content": h["text"]})
            elif h["role"] == "assistant":
                msgs.append(h["raw"])
            else:
                msgs.extend({"role": "tool", "tool_call_id": r["id"], "content": r["output"]} for r in h["results"])
        body = {"model": self.model, "messages": msgs, "max_tokens": self.max_output,
                "tools": [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.schema}} for t in tools]}
        if self.reasoning:
            body["reasoning_effort"] = self.reasoning
        _, p = _post(self.base_url.rstrip("/") + "/chat/completions", {"authorization": f"Bearer {self.key}"} if self.key else {}, body, self.timeout_s)
        ch = (p.get("choices") or [{}])[0]
        m = ch.get("message") or {}
        calls = []
        for tc in m.get("tool_calls") or []:
            try:
                args = json.loads((tc.get("function") or {}).get("arguments") or "{}")
            except ValueError:
                args = {"_unparsed_arguments": (tc.get("function") or {}).get("arguments")}
            calls.append(ToolCall(tc.get("id") or "c", (tc.get("function") or {}).get("name", ""), args))
        u = p.get("usage") or {}
        raw = {"role": "assistant", "content": m.get("content") or "",
               **({"reasoning_content": m["reasoning_content"]} if m.get("reasoning_content") else {}),
               **({"tool_calls": m["tool_calls"]} if m.get("tool_calls") else {})}
        return Turn(text=m.get("content") or "", calls=calls,
                    usage=dict(input=u.get("prompt_tokens"), cached_input=(u.get("prompt_tokens_details") or {}).get("cached_tokens"), cache_write=None,
                               output=u.get("completion_tokens"), reasoning=(u.get("completion_tokens_details") or {}).get("reasoning_tokens")),
                    stop=str(ch.get("finish_reason")), raw=raw, model=p.get("model"))


KINDS = {"anthropic": Anthropic, "openai": OpenAIResponses, "gemini": Gemini, "gemini-vertex": GeminiVertex, "chat": ChatCompat}


def with_retries(fn, log, attempts=6, base=4.0):
    """Retry the transient kinds with exponential backoff; raise anything else at once, and the last error at the end."""
    for i in range(attempts):
        try:
            return fn()
        except ProviderError as e:
            log(dict(event="provider_error", kind=e.kind, status=e.status, message=e.message, try_=i + 1))
            if e.kind not in TRANSIENT or i == attempts - 1:
                raise
            time.sleep(min(120.0, base * 2 ** i))
