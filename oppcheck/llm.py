"""One interface for every LLM call in Veriscope.

Why this exists:
- Free tiers are rate-limited, so every call goes through a rate limiter and a disk cache.
- Tests and the offline demo must run without network access, so a mock backend and an
  "offline" mode (cache only) are built in.
- Every call is logged with provider, model and settings, so the experiment log can cite real runs.

Agents only ever call `LLM.complete(...)`; they never import a provider SDK directly.
"""

from __future__ import annotations

import hashlib
import os
import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Literal, Protocol

from .config import ROOT, get_secret

Tier = Literal["fast", "strong"]


class OfflineCacheMiss(RuntimeError):
    """Raised in offline mode when a response is not in the cache."""


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    cached: bool
    latency_s: float

    def json(self) -> dict:
        """Parse the response as JSON, tolerating ```json fences."""
        raw = self.text.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw
            raw = raw.rsplit("```", 1)[0]
        return json.loads(raw)


class Backend(Protocol):
    name: str

    def generate(self, *, model: str, system: str, prompt: str, temperature: float,
                 json_mode: bool) -> str: ...


# ---------------------------------------------------------------- backends

@dataclass
class MockBackend:
    """Deterministic fake LLM for tests and offline development.

    `responder` receives (system, prompt) and returns the response text.
    By default it returns an empty JSON object.
    """

    responder: Callable[[str, str], str] = lambda system, prompt: "{}"
    name: str = "mock"
    calls: list[dict] = field(default_factory=list)

    def generate(self, *, model, system, prompt, temperature, json_mode):
        self.calls.append({"model": model, "system": system, "prompt": prompt})
        return self.responder(system, prompt)


def is_permanent_error(exc: Exception) -> bool:
    """A wrong or revoked key, a missing model or no permission: retrying won't help, so fail at once."""
    text = f"{type(exc).__name__} {exc}".lower()
    return any(k in text for k in ("api key", "api_key", "permission_denied", "unauthenticated", "401", "403",
                                   "invalid argument", "not found", "404"))


class GeminiBackend:
    name = "gemini"

    def __init__(self):
        from google import genai  # lazy: only needed when used
        from google.genai import types

        self._types = types
        self._client = genai.Client(api_key=get_secret("GEMINI_API_KEY"))

    def generate(self, *, model, system, prompt, temperature, json_mode):
        cfg = self._types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=temperature,
            response_mime_type="application/json" if json_mode else "text/plain",
        )
        resp = self._client.models.generate_content(model=model, contents=prompt, config=cfg)
        return resp.text or ""


class GroqBackend:
    name = "groq"

    def __init__(self):
        from groq import Groq  # lazy

        self._client = Groq(api_key=get_secret("GROQ_API_KEY"))

    def generate(self, *, model, system, prompt, temperature, json_mode):
        messages = ([{"role": "system", "content": system}] if system else []) + [
            {"role": "user", "content": prompt}
        ]
        kwargs = {"response_format": {"type": "json_object"}} if json_mode else {}
        resp = self._client.chat.completions.create(
            model=model, messages=messages, temperature=temperature, **kwargs
        )
        return resp.choices[0].message.content or ""


def make_backend(provider: str) -> Backend:
    if provider == "mock":
        return MockBackend()
    if provider == "gemini":
        return GeminiBackend()
    if provider == "groq":
        return GroqBackend()
    raise ValueError(f"Unknown LLM provider: {provider}")


# ---------------------------------------------------------------- client

class LLM:
    """Rate-limited, cached, logged LLM client."""

    def __init__(self, config: dict, backend: Backend | None = None,
                 call_log: Path | None = None):
        c = config["llm"]
        self.provider = c["provider"]
        self.backend = backend or make_backend(self.provider)
        self.models = c["models"].get(self.provider, {"fast": "mock", "strong": "mock"})
        self.temperature = float(c.get("temperature", 0))
        self.min_interval = 60.0 / max(1, int(c.get("requests_per_minute", 8)))
        self.max_retries = int(c.get("max_retries", 3))
        self.offline = bool(c.get("offline", False))
        self.cache_dir = ROOT / c.get("cache_dir", "logs/cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        # New answers are written here. Evaluation runs write to the committed cache; the web app sets
        # OPPCHECK_RUNTIME_CACHE so answers about students' own messages stay out of git (audit Q8).
        rt = os.environ.get("OPPCHECK_RUNTIME_CACHE", "").strip()
        default_dir = c.get("cache_dir", "logs/cache") == "logs/cache"
        self.write_dir = (ROOT / rt) if rt and default_dir else self.cache_dir
        self.call_log = call_log
        self._last_call = 0.0

    def _key(self, model: str, system: str, prompt: str, json_mode: bool) -> str:
        blob = json.dumps([self.backend.name, model, system, prompt, self.temperature, json_mode])
        return hashlib.sha256(blob.encode()).hexdigest()

    def _wait_turn(self):
        gap = time.monotonic() - self._last_call
        if gap < self.min_interval:
            time.sleep(self.min_interval - gap)
        self._last_call = time.monotonic()

    def complete(self, prompt: str, *, system: str = "", tier: Tier = "fast",
                 json_mode: bool = True, tag: str = "") -> LLMResponse:
        model = self.models[tier]
        key = self._key(model, system, prompt, json_mode)
        cache_file = self.cache_dir / f"{key}.json"
        if not cache_file.exists() and self.write_dir != self.cache_dir:
            cache_file = self.write_dir / f"{key}.json"
        start = time.monotonic()

        text = None
        if cache_file.exists():
            try:
                text = json.loads(cache_file.read_text(encoding="utf-8"))["text"]
            except (json.JSONDecodeError, KeyError, OSError):
                text = None     # a damaged or half-written entry is a cache miss (audit Q8)
        if text is not None:
            resp = LLMResponse(text, self.backend.name, model, True, 0.0)
        elif self.offline:
            raise OfflineCacheMiss(f"No cached response for {tag or 'call'} ({key[:10]}).")
        else:
            text = self._call_with_retries(model, system, prompt, json_mode)
            self.write_dir.mkdir(parents=True, exist_ok=True)
            out = self.write_dir / f"{key}.json"
            tmp = out.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps({"text": text, "model": model}), encoding="utf-8")
            os.replace(tmp, out)      # atomic, so another session never reads half a file
            resp = LLMResponse(text, self.backend.name, model, False,
                               round(time.monotonic() - start, 3))

        self._log(tag, key, resp)
        return resp

    def _call_with_retries(self, model, system, prompt, json_mode) -> str:
        delay = 5.0
        for attempt in range(self.max_retries + 1):
            if self.backend.name != "mock":
                self._wait_turn()
            try:
                return self.backend.generate(model=model, system=system, prompt=prompt,
                                             temperature=self.temperature, json_mode=json_mode)
            except Exception as exc:  # rate limits and transient errors
                if attempt == self.max_retries or is_permanent_error(exc):
                    raise
                time.sleep(delay)
                delay *= 2
        raise AssertionError("unreachable")

    def _log(self, tag: str, key: str, resp: LLMResponse):
        if not self.call_log:
            return
        self.call_log.parent.mkdir(parents=True, exist_ok=True)
        with open(self.call_log, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "tag": tag, "key": key[:16], "provider": resp.provider, "model": resp.model,
                "cached": resp.cached, "latency_s": resp.latency_s,
                "temperature": self.temperature,
            }) + "\n")
