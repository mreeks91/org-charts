import pytest

from org_charts.exceptions import ImageLoadError
from org_charts.image_loader import resolve_inputs, validate_image_file

PNG_HEADER = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG_HEADER = b"\xff\xd8\xff\xe0" + b"\x00" * 32
NOT_AN_IMAGE = b"this is definitely not an image" * 4


def test_resolve_inputs_single_valid_file(tmp_path):
    image_path = tmp_path / "chart.png"
    image_path.write_bytes(PNG_HEADER)

    resolved = resolve_inputs(str(image_path))

    assert resolved == [image_path]


def test_resolve_inputs_missing_path_raises(tmp_path):
    with pytest.raises(ImageLoadError):
        resolve_inputs(str(tmp_path / "missing.png"))


def test_resolve_inputs_unsupported_extension_raises(tmp_path):
    bad_path = tmp_path / "chart.txt"
    bad_path.write_bytes(PNG_HEADER)

    with pytest.raises(ImageLoadError):
        resolve_inputs(str(bad_path))


def test_resolve_inputs_mislabeled_file_rejected_by_signature_sniff(tmp_path):
    bad_path = tmp_path / "chart.png"
    bad_path.write_bytes(NOT_AN_IMAGE)

    with pytest.raises(ImageLoadError):
        validate_image_file(bad_path)


def test_resolve_inputs_directory_non_recursive(tmp_path):
    (tmp_path / "a.png").write_bytes(PNG_HEADER)
    (tmp_path / "b.jpg").write_bytes(JPEG_HEADER)
    (tmp_path / "notes.txt").write_text("ignore me", encoding="utf-8")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "c.png").write_bytes(PNG_HEADER)

    resolved = resolve_inputs(str(tmp_path))

    assert sorted(p.name for p in resolved) == ["a.png", "b.jpg"]


def test_resolve_inputs_empty_directory_raises(tmp_path):
    with pytest.raises(ImageLoadError):
        resolve_inputs(str(tmp_path))


def test_resolve_inputs_directory_with_one_bad_signature_raises(tmp_path):
    (tmp_path / "a.png").write_bytes(PNG_HEADER)
    (tmp_path / "b.png").write_bytes(NOT_AN_IMAGE)

    with pytest.raises(ImageLoadError):
        resolve_inputs(str(tmp_path))
