"""org-charts CLI: `process` and `subtree` subcommands."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from org_charts.config import AppConfig, load_config
from org_charts.exceptions import OrgChartsError
from org_charts.extraction import process_inputs
from org_charts.image_loader import resolve_inputs
from org_charts.logging_setup import configure_logging
from org_charts.schema import OrgChartExtraction
from org_charts.tree import find_people


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="org-charts")
    subparsers = parser.add_subparsers(dest="command", required=True)

    process_parser = subparsers.add_parser("process", help="Extract org chart(s) from image(s)")
    process_parser.add_argument("input", help="Path to an image file or a directory of images")
    process_parser.add_argument("--output", "-o", dest="output", default=None, help="Output directory")
    process_parser.add_argument("--model", default=None, help="Override the LLM model")
    process_parser.add_argument("--max-attempts", type=int, default=None, dest="max_attempts")
    process_parser.add_argument("--overwrite", dest="overwrite", action="store_true", default=None)
    process_parser.add_argument("--no-overwrite", dest="overwrite", action="store_false")
    process_parser.add_argument("--log-level", default=None, dest="log_level")
    process_parser.add_argument("--log-file", default=None, dest="log_file")

    subtree_parser = subparsers.add_parser("subtree", help="Look up a person's subtree in an extracted JSON file")
    subtree_parser.add_argument("json_file", help="Path to a previously generated org chart JSON file")
    subtree_parser.add_argument("--person", required=True, help="Name substring to search for (case-insensitive)")
    subtree_parser.add_argument("--output", "-o", dest="output", default=None, help="Write result to this file instead of stdout")
    subtree_parser.add_argument("--pretty", dest="pretty", action="store_true", default=True)
    subtree_parser.add_argument("--no-pretty", dest="pretty", action="store_false")

    return parser


def _run_process(args: argparse.Namespace, config: AppConfig) -> int:
    output_dir = Path(args.output or config.output_dir)
    model = args.model or config.llm_model
    max_attempts = args.max_attempts or config.max_attempts
    overwrite = bool(args.overwrite) if args.overwrite is not None else False

    try:
        image_paths = resolve_inputs(args.input)
    except OrgChartsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    result = process_inputs(
        image_paths,
        output_dir,
        model=model,
        max_attempts=max_attempts,
        overwrite=overwrite,
    )

    for path in result.succeeded:
        print(f"wrote {path}")
    for image_path, error in result.failed:
        print(f"failed {image_path}: {error}", file=sys.stderr)

    return 1 if result.failed else 0


def _run_subtree(args: argparse.Namespace) -> int:
    json_path = Path(args.json_file)
    if not json_path.is_file():
        print(f"error: file not found: {json_path}", file=sys.stderr)
        return 1

    extraction = OrgChartExtraction.model_validate(json.loads(json_path.read_text(encoding="utf-8")))
    matches = find_people(extraction.roots, args.person)
    if not matches:
        print(f"no matches for {args.person!r}", file=sys.stderr)
        return 1

    indent = 2 if args.pretty else None
    payload = json.dumps([m.model_dump() for m in matches], indent=indent, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(payload, encoding="utf-8")
    else:
        print(payload)
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)

    config = load_config()
    log_level = getattr(args, "log_level", None) or config.log_level
    log_file = getattr(args, "log_file", None) or config.log_file
    configure_logging(log_level, log_file)

    if args.command == "process":
        exit_code = _run_process(args, config)
    elif args.command == "subtree":
        exit_code = _run_subtree(args)
    else:  # pragma: no cover - argparse enforces valid subcommands
        parser.error(f"unknown command: {args.command}")
        return

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
