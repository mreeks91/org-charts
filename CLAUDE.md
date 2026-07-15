# CLAUDE.md

Living reference for working on org-charts. Keep this up to date as the source of truth for how
the code actually works.

## Commands

```
pip install -e .\libs\openai-chat-client
pip install -e .
py -m pytest tests/
org-charts process <image-or-dir> [--output DIR] [--model MODEL] [--overwrite]
org-charts subtree <json-file> --person "<name>"
```

There is no configured linter or formatter — no ruff, flake8, black, or mypy setup, matching
email-ingestion's intentional stance. Code style is consistent manual convention (type hints via
`from __future__ import annotations`, dataclasses/Pydantic models, no docstring bloat).

## Architecture

Single-pass pipeline, one LLM call per image:

```
image_loader.resolve_inputs() -> prompts.build_prompts() -> llm.extract_raw_payload()
  -> schema.LLMOrgChartPayload -> extraction.process_image() stamps provenance
  -> schema.OrgChartExtraction -> output.write_json()
```

Plus a separate, no-LLM lookup path: `tree.find_people()` reads an already-written JSON file
(via `cli.py subtree`) and returns matched nodes — since `PersonNode.children` already *is* that
person's full reporting subtree by construction, no subtree-reconstruction step exists anywhere.

## Module map

| Module | Role |
|---|---|
| `org_charts/config.py` | `AppConfig` frozen dataclass + `load_config()`, reads `ORG_CHARTS_*` env vars |
| `org_charts/env.py` | Minimal `.env` file loader (no `python-dotenv` dependency) |
| `org_charts/logging_setup.py` | `configure_logging(level, log_file)` |
| `org_charts/exceptions.py` | `OrgChartsError`, `ImageLoadError`, `OrgChartExtractionError` |
| `org_charts/schema.py` | Pydantic models: `PersonNode`, `LLMOrgChartPayload`, `OrgChartExtraction` |
| `org_charts/prompts.py` | System/user prompt text for the vision extraction call |
| `org_charts/llm.py` | `extract_raw_payload()`: calls `openai_chat_client.chat_json`, retries, validates |
| `org_charts/image_loader.py` | `resolve_inputs()`, magic-byte image signature validation (no Pillow) |
| `org_charts/extraction.py` | `process_image()` / `process_inputs()` orchestration, `BatchResult` |
| `org_charts/tree.py` | `find_people()`, `flatten()`, `count_people()` over an in-memory forest |
| `org_charts/output.py` | `write_json()` (owns the overwrite/skip decision), `output_path_for()` |
| `org_charts/cli.py` | argparse entry point: `process` and `subtree` subcommands |

## Key patterns / gotchas

- **`chat_json()` requires a dict-shaped response.** The vendored `openai_chat_client.chat_json`
  raises `ValueError` if the parsed JSON isn't a `dict` (see
  `libs/openai-chat-client/src/openai_chat_client/client.py`). This is why the top-level LLM
  contract is a wrapper object (`{"roots": [...], "legend_detected": ..., "legend_raw_text": ...}`)
  rather than a bare JSON array — "multiple roots" could not otherwise be represented.
- **No `get_subtree()` function exists anywhere.** A matched `PersonNode`'s `.children` already
  *is* its full reporting subtree by construction — that's the entire point of the schema shape.
- **Tri-state `is_gartner_client`**: `None` means "this chart has no color-coded legend at all,"
  distinct from `False` ("legend exists, this person doesn't match it"). Don't collapse these.
- **Test seam for the LLM call**: `org_charts/llm.py` imports `chat_json` by name at module
  scope (`from openai_chat_client import chat_json`). Tests monkeypatch
  `org_charts.llm.chat_json` directly — no real `OPENAI_*` env vars or network access needed for
  any test in this repo.
- **`process_image()` never writes a partial/invalid file.** Either a fully valid
  `OrgChartExtraction` is written, or nothing is written and the error propagates. An empty
  `roots` list after successful validation is treated as a hard error, not an empty artifact.
- **`process_inputs()` isolates per-image failures** — one bad image in a batch doesn't abort the
  rest; see `BatchResult(succeeded, failed)`.
- **Logging deviates slightly from email-ingestion's convention**: the stream handler here uses
  the configured log level (not hardcoded to WARNING), since org-charts is used interactively via
  CLI and terminal progress feedback is more useful here than in email-ingestion's batch/dashboard
  context.

## Deliberate scope-downs vs. email-ingestion

Do not assume these email-ingestion patterns apply here — they were deliberately left out because
org-charts makes exactly one LLM call per image and has no multi-stage pipeline:

- No `commands/`/`pipeline/` subpackage split — one flat `cli.py` covers the 2 subcommands.
- No `util/` subpackage — the one small helper (`env.py`) doesn't warrant a package.
- No `scripts/` directory — the CLI already covers the one workflow end to end.
- No `docs/` folder — this README is enough at this size.
- No database, no SQLAlchemy — output is plain JSON files on disk.
- No `LlmCallBudget`/parent-child budget machinery, no `StructuredLogger`/correlation-id — there's
  no multi-call fan-out per run to budget or correlate.

## Testing

Flat `tests/` directory, no shared `conftest.py`, run via `py -m pytest tests/`. No mocking
library — LLM behavior is controlled via `monkeypatch.setattr("org_charts.llm.chat_json", stub)`.
