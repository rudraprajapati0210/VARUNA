import asyncio
import json
import logging
import os
import time

import httpx

from .schema import functions, tools

log = logging.getLogger("varuna")
health = {}
cooldown = {}


def config():
    for name, url, model in [
        ("groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
        (
            "gemini",
            "https://generativelanguage.googleapis.com/v1beta/openai",
            "gemini-3.6-flash",
        ),
        ("ollama", os.getenv("OLLAMA_URL", "").rstrip("/"), "qwen3.5:4b"),
        ("nim", "https://integrate.api.nvidia.com/v1", "nvidia/nemotron-3.5-bolt-e4b"),
    ]:
        key = os.getenv("NVIDIA_API_KEY" if name == "nim" else name.upper() + "_API_KEY")
        if (
            name == "ollama"
            and url in ("http://localhost:11434", "http://127.0.0.1:11434")
        ) or (name != "ollama" and key):
            yield Provider(name, url, os.getenv(name.upper() + "_MODEL") or model, key)


def validate(calls):
    if not 1 <= len(calls) <= 6:
        raise ValueError("call count")
    result = []
    for c in calls:
        name = c["name"]
        args = c["arguments"]
        result.append(
            (
                name,
                tools[name].model_validate_json(
                    args if isinstance(args, str) else json.dumps(args)
                ),
            )
        )
    return result


class MockProvider:
    name = "mock"

    def __init__(self, calls):
        self.calls = calls

    async def plan(self, messages):
        return validate(self.calls)


class Provider:
    def __init__(self, name, url, model, key):
        self.name = name
        self.model = model
        self.url = url
        self.local = name == "ollama"
        self.headers = {} if self.local else {"Authorization": "Bearer " + key}

    async def probe(self):
        try:
            async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
                res = await client.get(
                    self.url + ("/api/tags" if self.local else "/models"),
                    headers=self.headers,
                )
                rows = res.raise_for_status().json()["models" if self.local else "data"]
                return any(
                    r.get("id", r.get("name", "")).removeprefix("models/") == self.model
                    for r in rows
                )
        except (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError):
            return False

    async def plan(self, messages):
        payload = dict(
            model=self.model, messages=messages, tools=functions, stream=True
        )
        if self.local:
            payload.update(
                think=False, options=dict(temperature=0, num_ctx=8192, num_predict=500)
            )
        else:
            payload.update(tool_choice="auto", temperature=0, max_tokens=700)
        if self.name == "gemini":
            payload["reasoning_effort"] = "low"
        url = self.url + ("/api/chat" if self.local else "/chat/completions")
        calls = {}
        async with httpx.AsyncClient(
            timeout=float(os.getenv("CHAT_TIMEOUT", "45")), trust_env=False
        ) as client:
            async with client.stream(
                "POST", url, json=payload, headers=self.headers
            ) as r:
                r.raise_for_status()
                async for line in r.aiter_lines():
                    if not line or line.startswith(":"):
                        continue
                    line = line.removeprefix("data:").strip()
                    if line == "[DONE]":
                        break
                    part = json.loads(line)
                    if not self.local and not part.get("choices"):
                        continue
                    delta = (
                        part["message"] if self.local else part["choices"][0]["delta"]
                    )
                    for i, item in enumerate(delta.get("tool_calls") or []):
                        f = item["function"]
                        if self.local:
                            calls[len(calls)] = f
                        else:
                            target = calls.setdefault(
                                item.get("index", i), dict(name="", arguments="")
                            )
                            for k in target:
                                target[k] += f.get(k) or ""
                        if len(calls) > 6:
                            raise ValueError("too many")
        return validate(list(calls.values()))


async def plan(message, state, providers=None):
    prompt = "You route VARUNA requests to tools. Only tool calls are usable. Never invent measurements, dates, locations, assets or scenario changes. Omit optional fields when unknown. For followups omit place to reuse selection. Use compare_forecasts for rainfall comparisons and explanations. Use search_knowledge_base for factual questions."
    messages = [
        dict(role="system", content=prompt),
        dict(
            role="user",
            content=json.dumps(
                dict(context=state, request=message), ensure_ascii=False
            ),
        ),
    ]
    for provider in config() if providers is None else providers:
        name = provider.name
        if cooldown.get(name, 0) > time.monotonic():
            continue
        for attempt in range(2):
            try:
                async with asyncio.timeout(float(os.getenv("CHAT_TIMEOUT", "45"))):
                    calls = await provider.plan(messages)
                health[name] = "ok"
                log.info("provider=%s calls=%s", name, len(calls))
                return name, calls
            except (
                httpx.HTTPError,
                TimeoutError,
                KeyError,
                TypeError,
                ValueError,
                IndexError,
                AttributeError,
            ) as exc:
                code = (
                    exc.response.status_code
                    if isinstance(exc, httpx.HTTPStatusError)
                    else 0
                )
                health[name] = str(code or "invalid or unavailable")
                log.warning("provider=%s status=%s error_type=%s", name, health[name], type(exc).__name__)
                if code == 429:
                    delay = exc.response.headers.get("retry-after", "60")
                    cooldown[name] = time.monotonic() + (
                        int(delay) if delay.isdigit() else 60
                    )
                if (
                    not isinstance(exc, (httpx.HTTPError, TimeoutError))
                    or 400 <= code < 500
                    or attempt
                ):
                    break
                await asyncio.sleep(0.3 * 2**attempt)
    return "deterministic-demo", []
