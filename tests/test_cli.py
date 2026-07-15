import json
from pathlib import Path

import pytest

import org_charts.cli as cli_module
from org_charts.config import AppConfig
from org_charts.extraction import BatchResult


@pytest.fixture(autouse=True)
def _isolate_dotenv(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli_module, "configure_logging", lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, "load_config", lambda: AppConfig())


def test_process_missing_required_arg_exits_nonzero(monkeypatch, capsys):
    with pytest.raises(SystemExit):
        cli_module.main(["process"])


def test_process_success_exits_zero(monkeypatch, tmp_path, capsys):
    image_path = tmp_path / "chart.png"
    image_path.write_bytes(b"fake")
    written = tmp_path / "out" / "chart.json"

    monkeypatch.setattr(cli_module, "resolve_inputs", lambda input_path: [image_path])
    monkeypatch.setattr(
        cli_module,
        "process_inputs",
        lambda *args, **kwargs: BatchResult(succeeded=[written], failed=[]),
    )

    with pytest.raises(SystemExit) as exc_info:
        cli_module.main(["process", str(image_path), "--output", str(tmp_path / "out")])

    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert str(written) in out


def test_process_reports_failures_and_exits_nonzero(monkeypatch, tmp_path, capsys):
    image_path = tmp_path / "chart.png"
    image_path.write_bytes(b"fake")

    monkeypatch.setattr(cli_module, "resolve_inputs", lambda input_path: [image_path])
    monkeypatch.setattr(
        cli_module,
        "process_inputs",
        lambda *args, **kwargs: BatchResult(succeeded=[], failed=[(image_path, "boom")]),
    )

    with pytest.raises(SystemExit) as exc_info:
        cli_module.main(["process", str(image_path)])

    assert exc_info.value.code == 1
    err = capsys.readouterr().err
    assert "boom" in err


def test_subtree_missing_person_arg_exits_nonzero():
    with pytest.raises(SystemExit):
        cli_module.main(["subtree", "chart.json"])


def test_subtree_reads_real_fixture_and_prints_match(tmp_path, capsys):
    fixture = {
        "roots": [
            {
                "name": "Jane Smith",
                "title": "CEO",
                "children": [
                    {"name": "John Doe", "title": "VP Sales", "children": []},
                ],
            }
        ],
        "legend_detected": False,
        "legend_raw_text": None,
        "source_image": "chart.png",
        "model": "gpt-41",
        "extracted_at": "2026-07-15T00:00:00+00:00",
    }
    json_path = tmp_path / "chart.json"
    json_path.write_text(json.dumps(fixture), encoding="utf-8")

    with pytest.raises(SystemExit) as exc_info:
        cli_module.main(["subtree", str(json_path), "--person", "John"])

    assert exc_info.value.code == 0
    out = json.loads(capsys.readouterr().out)
    assert out[0]["name"] == "John Doe"


def test_subtree_no_match_exits_nonzero(tmp_path, capsys):
    fixture = {
        "roots": [{"name": "Jane Smith", "title": "CEO", "children": []}],
        "legend_detected": False,
        "legend_raw_text": None,
        "source_image": "chart.png",
        "model": "gpt-41",
        "extracted_at": "2026-07-15T00:00:00+00:00",
    }
    json_path = tmp_path / "chart.json"
    json_path.write_text(json.dumps(fixture), encoding="utf-8")

    with pytest.raises(SystemExit) as exc_info:
        cli_module.main(["subtree", str(json_path), "--person", "Nobody"])

    assert exc_info.value.code == 1
