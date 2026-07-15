"""Minimal dotenv file loader."""

from __future__ import annotations

from pathlib import Path
import os


def _normalize_env_value(value: str) -> str:
    if not value:
        return ""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    marker = " #"
    if marker in value:
        value = value.split(marker, 1)[0].rstrip()
    return value


def load_dotenv_file(path: str = ".env", *, override: bool = False) -> bool:
    env_path = Path(path)
    if not env_path.is_file():
        return False

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()

        key, sep, raw_value = line.partition("=")
        if not sep:
            continue
        key = key.strip()
        if not key:
            continue

        if not override and key in os.environ:
            continue
        os.environ[key] = _normalize_env_value(raw_value.strip())

    return True
