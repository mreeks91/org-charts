"""Image input resolution and lightweight validation.

Raw image bytes are sent straight to the vision API — no local decoding or
resizing is needed, so this module deliberately avoids a Pillow dependency.
"""

from __future__ import annotations

from pathlib import Path

from org_charts.exceptions import ImageLoadError

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

_SIGNATURES: tuple[tuple[bytes, int], ...] = (
    (b"\x89PNG\r\n\x1a\n", 0),
    (b"\xff\xd8\xff", 0),
    (b"BM", 0),
    (b"II*\x00", 0),
    (b"MM\x00*", 0),
    (b"RIFF", 0),  # WebP: RIFF....WEBP — WEBP marker checked separately below
)


def _has_valid_signature(data: bytes) -> bool:
    if not data:
        return False
    for signature, offset in _SIGNATURES:
        if data[offset : offset + len(signature)] == signature:
            if signature == b"RIFF":
                return data[8:12] == b"WEBP"
            return True
    return False


def validate_image_file(path: Path) -> None:
    if not path.is_file():
        raise ImageLoadError(f"Image file not found: {path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ImageLoadError(f"Unsupported image extension: {path.suffix} ({path})")
    with path.open("rb") as handle:
        header = handle.read(16)
    if not _has_valid_signature(header):
        raise ImageLoadError(f"File does not look like a valid image: {path}")


def resolve_inputs(input_path: str) -> list[Path]:
    path = Path(input_path)
    if path.is_dir():
        files = sorted(
            p for p in path.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        )
        if not files:
            raise ImageLoadError(f"No supported image files found in directory: {path}")
        for file_path in files:
            validate_image_file(file_path)
        return files
    if path.is_file():
        validate_image_file(path)
        return [path]
    raise ImageLoadError(f"Input path not found: {path}")
