"""LLM extraction: calls the vendored openai-chat-client and validates its output."""

from __future__ import annotations

import logging
import time

import requests
from pydantic import ValidationError

from openai_chat_client import ImageInput, chat_json

from org_charts.exceptions import OrgChartExtractionError
from org_charts.schema import LLMOrgChartPayload

logger = logging.getLogger(__name__)


def extract_raw_payload(
    image: ImageInput,
    system_prompt: str,
    user_prompt: str,
    *,
    model: str | None = None,
    max_attempts: int = 3,
    backoff_seconds: float = 1.0,
) -> LLMOrgChartPayload:
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            raw = chat_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                model=model,
                images=[image],
            )
            return LLMOrgChartPayload.model_validate(raw)
        except (requests.RequestException, ValueError, ValidationError) as exc:
            last_error = exc
            logger.warning("extraction attempt %d/%d failed: %s", attempt, max_attempts, exc)
            if attempt < max_attempts:
                time.sleep(backoff_seconds * attempt)
    raise OrgChartExtractionError(
        f"LLM extraction failed after {max_attempts} attempts: {last_error}"
    ) from last_error
