# openai-chat-client

Small reusable chat client that supports text-only and text+image requests against Azure OpenAI-style chat completions endpoints.

## Install

```powershell
pip install -e .\libs\openai-chat-client
```

## Environment

- `OPENAI_BASE_URL`
- `OPENAI_MODEL_ENDPOINT` (e.g. `gpt-41`, `gpt-41-mini`)
- `OPENAI_API_VERSION`
- `OPENAI_API_KEY`
- `OPENAI_LOG_USAGE` (`true`/`false`, default `true`)

When `OPENAI_LOG_USAGE=true`, each request logs token usage (`prompt_tokens`, `completion_tokens`, `total_tokens`) to logger `openai_chat_client.usage`.

The parent application configures this logger through `email_ingestion.util.logging.configure_logging`, so usage events are written to `EMAIL_INGEST_LOG_FILE` and can be summarized with `email-ingest usage`.

## Usage

```python
from openai_chat_client import (
    chat,
    chat_json,
    ImageInput,
    set_usage_run_id,
    summarize_usage_by_run,
)

set_usage_run_id("enrich-run-20260219-001")

text = chat("You are helpful.", "Summarize this email.")

vision = chat_json(
    system_prompt="Return JSON only.",
    user_prompt="Describe this image.",
    images=[ImageInput.from_path(r"C:\tmp\image.png")],
)

summaries = summarize_usage_by_run(r"C:\path\to\email_ingest.log", n_runs=10)
for row in summaries:
    print(row.run_id, row.requests, row.total_tokens)
```

## Notes

- `chat_json` expects the model response to be JSON parseable.
- `ImageInput.from_path(...)` loads image bytes and infers the MIME type for vision requests.
- `set_usage_run_id(...)` scopes usage rows to the current ingestion/enrichment run.
