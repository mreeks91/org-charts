# AGENTS.md

Condensed original-spec doc for org-charts, for fast orientation in future sessions.

## Objective

Turn images of org charts into structured JSON reporting hierarchies:

- Root(s) = seniormost people with no manager shown above them; multiple roots supported.
- Direct reports nest recursively under their manager, so a person's full reporting subtree is
  just their node's `children`.
- Job titles captured when present.
- Gartner-client status, often shown via a color-coded legend, is extracted per person when
  present (tri-state: unknown-because-no-legend vs. explicitly true/false).

## Confirmed architecture decisions

1. Vendor `openai-chat-client` from email-ingestion into `libs/openai-chat-client`, installed as
   a local editable pip package — for all LLM calls, per project requirement.
2. Output is plain JSON files on disk, one per processed image. No database.
3. Pydantic models validate the LLM's JSON-mode output into a recursive tree schema.
4. One image in -> one tree (forest) out. No multi-image stitching.

## Schema shape

```
OrgChartExtraction
  roots: list[PersonNode]
  legend_detected: bool
  legend_raw_text: str | None
  source_image: str
  model: str
  extracted_at: str  # ISO 8601 UTC

PersonNode
  name: str | None
  title: str | None
  is_gartner_client: bool | None   # tri-state
  raw_color: str | None
  notes: str | None
  children: list[PersonNode]
```

Wrapper object (not a bare array) because `openai_chat_client.chat_json()` requires the parsed
response to be a JSON object.

## Package layout

See `CLAUDE.md` for the full module map and key patterns/gotchas — that file is the maintained,
current-state reference; this file only captures the original intent.
