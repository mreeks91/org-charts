"""Writing OrgChartExtraction results to disk."""

from __future__ import annotations

import json
from pathlib import Path

from org_charts.schema import OrgChartExtraction


def output_path_for(source_image: Path, output_dir: Path) -> Path:
    return output_dir / f"{source_image.stem}.json"


def write_json(extraction: OrgChartExtraction, output_path: Path, *, overwrite: bool = True) -> bool:
    """Write the extraction to disk. Returns False (no write) if output_path
    already exists and overwrite=False, True otherwise."""

    if output_path.exists() and not overwrite:
        return False
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(extraction.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return True
