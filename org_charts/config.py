"""Configuration loading for org-charts."""

from __future__ import annotations

from dataclasses import dataclass
import os

from org_charts.env import load_dotenv_file


@dataclass(frozen=True)
class AppConfig:
    output_dir: str = "output"
    max_attempts: int = 3
    log_level: str = "INFO"
    log_file: str | None = None
    llm_model: str | None = None


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def load_config() -> AppConfig:
    if _as_bool(os.getenv("ORG_CHARTS_LOAD_DOTENV"), True):
        load_dotenv_file(".env", override=False)
    output_dir = os.getenv("ORG_CHARTS_OUTPUT_DIR", "output")
    max_attempts = max(1, int(os.getenv("ORG_CHARTS_MAX_ATTEMPTS", "3")))
    log_level = os.getenv("ORG_CHARTS_LOG_LEVEL", "INFO")
    log_file = os.getenv("ORG_CHARTS_LOG_FILE") or None
    llm_model = os.getenv("OPENAI_MODEL_ENDPOINT") or None
    return AppConfig(
        output_dir=output_dir,
        max_attempts=max_attempts,
        log_level=log_level,
        log_file=log_file,
        llm_model=llm_model,
    )
