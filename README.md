# org-charts

Extract reporting-hierarchy JSON from images of org charts using a vision LLM.

Given a photo or screenshot of an org chart, `org-charts` produces a JSON tree where:

- The root(s) are the seniormost people shown (no manager above them). Multiple roots are
  supported (e.g. co-CEOs, or multiple disconnected charts in one image).
- Each person's direct reports are nested under them in `children`, recursively — so a person's
  full reporting subtree is just their node.
- Job titles are captured when printed on the chart.
- Gartner-client status, when the chart uses a color-coded legend for it, is extracted per
  person as `is_gartner_client` plus the raw observed color.

## Install

```
pip install -e .\libs\openai-chat-client
pip install -e .
```

## Environment variables

Copy `.env.example` to `.env` and fill in the LLM credentials:

```
OPENAI_BASE_URL=          # required, no default
OPENAI_API_VERSION=       # required, no default
OPENAI_API_KEY=           # required, no default
OPENAI_MODEL_ENDPOINT=gpt-41
OPENAI_LOG_USAGE=true

ORG_CHARTS_OUTPUT_DIR=output
ORG_CHARTS_MAX_ATTEMPTS=3
ORG_CHARTS_LOG_LEVEL=INFO
ORG_CHARTS_LOG_FILE=
ORG_CHARTS_LOAD_DOTENV=true
```

## Usage

Process a single image or a directory of images:

```
org-charts process path\to\chart.png
org-charts process path\to\chart_images_dir --output out --model gpt-41
```

One JSON file is written per input image, named after the image (`chart.png` -> `chart.json`).
Existing outputs are skipped by default; pass `--overwrite` to force re-processing.

Look up a person's full reporting subtree from an already-generated JSON file (no LLM call):

```
org-charts subtree out\chart.json --person "Jane Smith"
```

## Example output

```json
{
  "roots": [
    {
      "name": "Jane Smith",
      "title": "Chief Executive Officer",
      "is_gartner_client": null,
      "raw_color": null,
      "notes": null,
      "children": [
        {
          "name": "John Doe",
          "title": "VP Sales",
          "is_gartner_client": true,
          "raw_color": "blue",
          "notes": null,
          "children": []
        }
      ]
    }
  ],
  "legend_detected": true,
  "legend_raw_text": "Blue = Gartner Client",
  "source_image": "path\\to\\chart.png",
  "model": "gpt-41",
  "extracted_at": "2026-07-15T18:00:00+00:00"
}
```

`is_gartner_client` is tri-state: `null` means the chart had no color-coded legend at all (not
"not a client" — genuinely undetermined), while `true`/`false` mean a legend was found and the
person was classified against it.

## Testing

```
py -m pytest tests/
```

No test requires real `OPENAI_*` credentials — the LLM call is stubbed at the
`org_charts.llm.chat_json` import seam.

## Limitations

- One image in, one tree out — a chart split across multiple images/slides is not stitched
  together automatically.
- No local OCR or image preprocessing; extraction quality depends entirely on what the vision
  model can read from the image as given.
