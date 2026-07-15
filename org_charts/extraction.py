"""Orchestrates image loading, LLM extraction, and output writing."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from openai_chat_client import ImageInput

from org_charts.exceptions import OrgChartsError
from org_charts.llm import extract_raw_payload
from org_charts.output import output_path_for, write_json
from org_charts.prompts import build_prompts
from org_charts.schema import OrgChartExtraction


@dataclass
class BatchResult:
    succeeded: list[Path] = field(default_factory=list)
    failed: list[tuple[Path, str]] = field(default_factory=list)


def process_image(
    image_path: Path,
    output_dir: Path,
    *,
    model: str | None = None,
    max_attempts: int = 3,
    overwrite: bool = False,
) -> Path | None:
    """Extract one image's org chart and write it to disk.

    Returns the written path, or None if skipped because an output already
    exists and overwrite=False. Raises OrgChartsError on failure; never
    writes a partial/invalid file.
    """

    destination = output_path_for(image_path, output_dir)
    if destination.exists() and not overwrite:
        return None

    system_prompt, user_prompt = build_prompts()
    image = ImageInput.from_path(str(image_path))
    payload = extract_raw_payload(
        image,
        system_prompt,
        user_prompt,
        model=model,
        max_attempts=max_attempts,
    )

    extraction = OrgChartExtraction(
        roots=payload.roots,
        legend_detected=payload.legend_detected,
        legend_raw_text=payload.legend_raw_text,
        source_image=str(image_path),
        model=model or "default",
        extracted_at=datetime.now(timezone.utc).isoformat(),
    )
    write_json(extraction, destination, overwrite=overwrite)
    return destination


def process_inputs(
    image_paths: list[Path],
    output_dir: Path,
    *,
    model: str | None = None,
    max_attempts: int = 3,
    overwrite: bool = False,
) -> BatchResult:
    result = BatchResult()
    for image_path in image_paths:
        try:
            written = process_image(
                image_path,
                output_dir,
                model=model,
                max_attempts=max_attempts,
                overwrite=overwrite,
            )
            if written is not None:
                result.succeeded.append(written)
        except OrgChartsError as exc:
            result.failed.append((image_path, str(exc)))
    return result
