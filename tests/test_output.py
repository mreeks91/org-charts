import json

from org_charts.output import output_path_for, write_json
from pathlib import Path
from org_charts.schema import OrgChartExtraction, PersonNode


def _extraction():
    return OrgChartExtraction(
        roots=[PersonNode(name="Jane Smith", title="CEO")],
        legend_detected=False,
        legend_raw_text=None,
        source_image="chart.png",
        model="gpt-41",
        extracted_at="2026-07-15T00:00:00+00:00",
    )


def test_output_path_for_derives_from_image_stem_not_person_name():
    path = output_path_for(Path("some_dir/chart_2026.png"), Path("out"))
    assert path == Path("out") / "chart_2026.json"


def test_write_json_creates_file_with_round_trippable_contents(tmp_path):
    output_path = tmp_path / "out" / "chart.json"
    wrote = write_json(_extraction(), output_path)

    assert wrote is True
    assert output_path.exists()
    data = json.loads(output_path.read_text(encoding="utf-8"))
    restored = OrgChartExtraction.model_validate(data)
    assert restored == _extraction()


def test_write_json_skips_existing_file_when_overwrite_false(tmp_path):
    output_path = tmp_path / "chart.json"
    write_json(_extraction(), output_path)
    output_path.write_text("SENTINEL", encoding="utf-8")

    wrote = write_json(_extraction(), output_path, overwrite=False)

    assert wrote is False
    assert output_path.read_text(encoding="utf-8") == "SENTINEL"


def test_write_json_overwrites_when_overwrite_true(tmp_path):
    output_path = tmp_path / "chart.json"
    write_json(_extraction(), output_path)
    output_path.write_text("SENTINEL", encoding="utf-8")

    wrote = write_json(_extraction(), output_path, overwrite=True)

    assert wrote is True
    assert output_path.read_text(encoding="utf-8") != "SENTINEL"
