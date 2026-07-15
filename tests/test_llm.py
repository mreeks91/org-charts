import pytest

from openai_chat_client import ImageInput

import org_charts.llm as llm_module
from org_charts.exceptions import OrgChartExtractionError

VALID_PAYLOAD = {
    "roots": [{"name": "Jane Smith", "title": "CEO", "children": []}],
    "legend_detected": False,
    "legend_raw_text": None,
}


def _image() -> ImageInput:
    return ImageInput.from_bytes(b"fake-bytes", mime_type="image/png")


def test_extract_raw_payload_succeeds_on_first_try(monkeypatch):
    calls = []

    def fake_chat_json(**kwargs):
        calls.append(kwargs)
        return VALID_PAYLOAD

    monkeypatch.setattr(llm_module, "chat_json", fake_chat_json)

    payload = llm_module.extract_raw_payload(_image(), "system", "user", model="gpt-41")

    assert payload.roots[0].name == "Jane Smith"
    assert calls[0]["model"] == "gpt-41"
    assert calls[0]["images"] == [_image()]


def test_extract_raw_payload_retries_then_succeeds(monkeypatch):
    attempts = {"count": 0}

    def flaky_chat_json(**kwargs):
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ValueError("Expected JSON object response")
        return VALID_PAYLOAD

    monkeypatch.setattr(llm_module, "chat_json", flaky_chat_json)
    monkeypatch.setattr(llm_module.time, "sleep", lambda *_: None)

    payload = llm_module.extract_raw_payload(
        _image(), "system", "user", max_attempts=3, backoff_seconds=0
    )

    assert attempts["count"] == 3
    assert payload.roots[0].name == "Jane Smith"


def test_extract_raw_payload_exhausts_attempts_and_raises(monkeypatch):
    def always_fails(**kwargs):
        raise ValueError("Expected JSON object response")

    monkeypatch.setattr(llm_module, "chat_json", always_fails)
    monkeypatch.setattr(llm_module.time, "sleep", lambda *_: None)

    with pytest.raises(OrgChartExtractionError):
        llm_module.extract_raw_payload(_image(), "system", "user", max_attempts=2, backoff_seconds=0)


def test_extract_raw_payload_retries_on_malformed_shape(monkeypatch):
    attempts = {"count": 0}

    def malformed_then_valid(**kwargs):
        attempts["count"] += 1
        if attempts["count"] == 1:
            return {"roots": []}  # fails the non-empty-roots validator
        return VALID_PAYLOAD

    monkeypatch.setattr(llm_module, "chat_json", malformed_then_valid)
    monkeypatch.setattr(llm_module.time, "sleep", lambda *_: None)

    payload = llm_module.extract_raw_payload(
        _image(), "system", "user", max_attempts=2, backoff_seconds=0
    )

    assert attempts["count"] == 2
    assert payload.roots[0].name == "Jane Smith"
