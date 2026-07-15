"""Azure/OpenAI chat client with optional image inputs."""

from __future__ import annotations

from dataclasses import dataclass
import base64
from collections import Counter
from contextvars import ContextVar
from datetime import datetime
import json
import logging
import mimetypes
import os
import re
import time
from pathlib import Path
from typing import Any, Iterable

import requests


usage_logger = logging.getLogger("openai_chat_client.usage")
_usage_run_id: ContextVar[str | None] = ContextVar("openai_chat_client_usage_run_id", default=None)


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise EnvironmentError(f"Missing env var: {name}")
    return value


def _resolve_model(model: str | None) -> str:
    if model:
        return model
    return os.getenv("OPENAI_MODEL_ENDPOINT", "gpt-41")


@dataclass(frozen=True)
class ImageInput:
    """Single image input for vision-capable chat requests."""

    data: bytes
    mime_type: str = "image/png"

    @classmethod
    def from_path(cls, path: str) -> "ImageInput":
        file_path = Path(path)
        mime_type, _ = mimetypes.guess_type(file_path.name)
        return cls(data=file_path.read_bytes(), mime_type=mime_type or "image/png")

    @classmethod
    def from_bytes(cls, data: bytes, mime_type: str = "image/png") -> "ImageInput":
        return cls(data=data, mime_type=mime_type)


@dataclass(frozen=True)
class UsageRunSummary:
    """Aggregated token usage for a single run_id."""

    run_id: str
    requests: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    first_logged_at_utc: str | None
    last_logged_at_utc: str | None
    models: dict[str, int]


def set_usage_run_id(run_id: str | None) -> None:
    """Set run scope for usage logging in the current context."""

    _usage_run_id.set(run_id)


def get_usage_run_id() -> str | None:
    """Get current run scope used for usage logging."""

    return _usage_run_id.get()


def _image_part(image: ImageInput) -> dict:
    encoded = base64.b64encode(image.data).decode("ascii")
    data_url = f"data:{image.mime_type};base64,{encoded}"
    return {"type": "image_url", "image_url": {"url": data_url}}


def build_payload(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    images: Iterable[ImageInput] | None = None,
    response_format: dict[str, Any] | None = None,
) -> dict[str, Any]:
    user_content: str | list[dict[str, Any]]
    image_items = list(images or [])
    if image_items:
        parts: list[dict[str, Any]] = [{"type": "text", "text": user_prompt}]
        parts.extend(_image_part(item) for item in image_items)
        user_content = parts
    else:
        user_content = user_prompt
    payload: dict[str, Any] = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "temperature": temperature,
    }
    if response_format is not None:
        payload["response_format"] = response_format
    return payload


def _extract_content(data: dict[str, Any]) -> str:
    content = data["choices"][0]["message"]["content"]
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict):
                if "text" in item:
                    text_parts.append(str(item["text"]))
                elif item.get("type") == "text":
                    text_parts.append(str(item.get("text", "")))
        return "\n".join(part for part in text_parts if part)
    return str(content)


def _bool_env(name: str, default: bool = True) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _extract_usage(data: dict[str, Any]) -> dict[str, Any]:
    usage = data.get("usage")
    if not isinstance(usage, dict):
        return {}
    return {
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
        "prompt_tokens_details": usage.get("prompt_tokens_details"),
        "completion_tokens_details": usage.get("completion_tokens_details"),
    }


def _log_usage(data: dict[str, Any], model: str, elapsed_ms: int, response_headers: dict[str, str]) -> None:
    if not _bool_env("OPENAI_LOG_USAGE", True):
        return
    usage = _extract_usage(data)
    if not usage:
        return
    headers_lower = {str(key).lower(): str(value) for key, value in response_headers.items()}
    record = {
        "event": "llm_token_usage",
        "logged_at_utc": datetime.utcnow().isoformat(),
        "run_id": get_usage_run_id(),
        "model": model,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "total_tokens": usage.get("total_tokens"),
        "prompt_tokens_details": usage.get("prompt_tokens_details"),
        "completion_tokens_details": usage.get("completion_tokens_details"),
        "elapsed_ms": elapsed_ms,
        "request_id": headers_lower.get("x-request-id")
        or headers_lower.get("apim-request-id")
        or headers_lower.get("x-ms-request-id"),
    }
    usage_logger.info(json.dumps(record, ensure_ascii=True, sort_keys=True))


def summarize_usage_by_run(log_path: str, n_runs: int = 10) -> list[UsageRunSummary]:
    """Return token usage summary grouped by run_id from a log file.

    The parser expects lines that include JSON payloads for `event=llm_token_usage`
    written by this client logger.
    """

    if n_runs <= 0:
        return []

    aggregates: dict[str, dict[str, Any]] = {}
    for event in _iter_usage_events(log_path):
        run_id = str(event.get("run_id") or "unscoped")
        model = str(event.get("model") or "unknown")
        logged_at = _as_iso(event.get("logged_at_utc"))
        prompt_tokens = _as_int(event.get("prompt_tokens"))
        completion_tokens = _as_int(event.get("completion_tokens"))
        total_tokens = _as_int(event.get("total_tokens"))
        if total_tokens == 0 and (prompt_tokens or completion_tokens):
            total_tokens = prompt_tokens + completion_tokens

        bucket = aggregates.setdefault(
            run_id,
            {
                "requests": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "first_logged_at_utc": None,
                "last_logged_at_utc": None,
                "models": Counter(),
            },
        )
        bucket["requests"] += 1
        bucket["prompt_tokens"] += prompt_tokens
        bucket["completion_tokens"] += completion_tokens
        bucket["total_tokens"] += total_tokens
        bucket["models"][model] += 1
        if logged_at:
            if bucket["first_logged_at_utc"] is None or logged_at < bucket["first_logged_at_utc"]:
                bucket["first_logged_at_utc"] = logged_at
            if bucket["last_logged_at_utc"] is None or logged_at > bucket["last_logged_at_utc"]:
                bucket["last_logged_at_utc"] = logged_at

    sorted_runs = sorted(
        aggregates.items(),
        key=lambda item: (
            item[1]["last_logged_at_utc"] or item[1]["first_logged_at_utc"] or "",
            item[0],
        ),
        reverse=True,
    )[:n_runs]

    return [
        UsageRunSummary(
            run_id=run_id,
            requests=data["requests"],
            prompt_tokens=data["prompt_tokens"],
            completion_tokens=data["completion_tokens"],
            total_tokens=data["total_tokens"],
            first_logged_at_utc=data["first_logged_at_utc"],
            last_logged_at_utc=data["last_logged_at_utc"],
            models=dict(sorted(data["models"].items())),
        )
        for run_id, data in sorted_runs
    ]


def _iter_usage_events(log_path: str):
    file_path = Path(log_path)
    if not file_path.exists():
        return
    with file_path.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            if "llm_token_usage" not in line:
                continue
            payload = _extract_json_from_log_line(line)
            if not payload:
                continue
            if payload.get("event") != "llm_token_usage":
                continue
            yield payload


def _extract_json_from_log_line(line: str) -> dict[str, Any] | None:
    start = line.find("{")
    if start < 0:
        return None
    try:
        payload = json.loads(line[start:].strip())
    except json.JSONDecodeError:
        return None
    if isinstance(payload, dict):
        return payload
    return None


def _as_int(value: Any) -> int:
    try:
        if value is None:
            return 0
        return int(value)
    except Exception:
        return 0


def _as_iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    return text or None


def chat(
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    temperature: float = 0.2,
    images: Iterable[ImageInput] | None = None,
    timeout_seconds: int = 120,
    response_format: dict[str, Any] | None = None,
) -> str:
    base_url = _require_env("OPENAI_BASE_URL").rstrip("/")
    api_version = _require_env("OPENAI_API_VERSION")
    api_key = _require_env("OPENAI_API_KEY")

    resolved_model = _resolve_model(model)
    url = f"{base_url}/{resolved_model}/v1/chat/completions?api-version={api_version}"
    headers = {
        "Content-Type": "application/json",
        "Ocp-Apim-Subscription-Key": api_key,
    }
    payload = build_payload(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=temperature,
        images=images,
        response_format=response_format,
    )
    started = time.perf_counter()
    resp = requests.post(url, json=payload, headers=headers, timeout=timeout_seconds)
    resp.raise_for_status()
    data = resp.json()
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    _log_usage(data=data, model=resolved_model, elapsed_ms=elapsed_ms, response_headers=dict(resp.headers))
    return _extract_content(data).strip()


def _extract_json_block(text: str) -> str:
    fenced = re.search(r"```(?:json)?\s*(\{.*\}|\[.*\])\s*```", text, flags=re.DOTALL)
    if fenced:
        return fenced.group(1)
    return text


def chat_json(
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    temperature: float = 0.1,
    images: Iterable[ImageInput] | None = None,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    text = chat(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        model=model,
        temperature=temperature,
        images=images,
        timeout_seconds=timeout_seconds,
        response_format={"type": "json_object"},
    )
    cleaned = _extract_json_block(text)
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object response")
    return parsed
