import json

import pytest

import org_charts.llm as llm_module
from org_charts.exceptions import OrgChartExtractionError
from org_charts.extraction import process_image, process_inputs

MULTI_LEVEL_PAYLOAD = {
    "roots": [
        {
            "name": "Jane Smith",
            "title": "CEO",
            "is_gartner_client": None,
            "raw_color": None,
            "children": [
                {
                    "name": "John Doe",
                    "title": "VP Sales",
                    "is_gartner_client": True,
                    "raw_color": "blue",
                    "children": [],
                }
            ],
        }
    ],
    "legend_detected": True,
    "legend_raw_text": "Blue = Gartner Client",
}


def _write_fake_image(tmp_path, name="chart.png"):
    path = tmp_path / name
    path.write_bytes(b"fake-image-bytes")
    return path


def test_process_image_writes_valid_extraction(monkeypatch, tmp_path):
    monkeypatch.setattr(llm_module, "chat_json", lambda **kwargs: MULTI_LEVEL_PAYLOAD)

    image_path = _write_fake_image(tmp_path)
    output_dir = tmp_path / "out"

    written = process_image(image_path, output_dir, model="gpt-41")

    assert written == output_dir / "chart.json"
    data = json.loads(written.read_text(encoding="utf-8"))
    assert data["roots"][0]["name"] == "Jane Smith"
    assert data["roots"][0]["children"][0]["is_gartner_client"] is True
    assert data["source_image"] == str(image_path)
    assert data["model"] == "gpt-41"
    assert "extracted_at" in data


def test_process_image_empty_roots_is_hard_error_and_writes_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(llm_module, "chat_json", lambda **kwargs: {"roots": []})

    image_path = _write_fake_image(tmp_path)
    output_dir = tmp_path / "out"

    with pytest.raises(OrgChartExtractionError):
        process_image(image_path, output_dir)

    assert not (output_dir / "chart.json").exists()


def test_process_image_skips_existing_output_by_default(monkeypatch, tmp_path):
    calls = {"count": 0}

    def fake_chat_json(**kwargs):
        calls["count"] += 1
        return MULTI_LEVEL_PAYLOAD

    monkeypatch.setattr(llm_module, "chat_json", fake_chat_json)

    image_path = _write_fake_image(tmp_path)
    output_dir = tmp_path / "out"

    process_image(image_path, output_dir)
    assert calls["count"] == 1

    result = process_image(image_path, output_dir, overwrite=False)
    assert result is None
    assert calls["count"] == 1


def test_process_inputs_isolates_failures(monkeypatch, tmp_path):
    good_image = _write_fake_image(tmp_path, "good.png")
    bad_image = _write_fake_image(tmp_path, "bad.png")
    bad_image.write_bytes(b"unparseable-bytes")

    def fake_chat_json(**kwargs):
        image = kwargs["images"][0]
        if image.data == b"unparseable-bytes":
            raise ValueError("Expected JSON object response")
        return MULTI_LEVEL_PAYLOAD

    monkeypatch.setattr(llm_module, "chat_json", fake_chat_json)
    monkeypatch.setattr(llm_module.time, "sleep", lambda *_: None)

    output_dir = tmp_path / "out"
    result = process_inputs([good_image, bad_image], output_dir, max_attempts=1)

    assert result.succeeded == [output_dir / "good.json"]
    assert len(result.failed) == 1
    assert result.failed[0][0] == bad_image
