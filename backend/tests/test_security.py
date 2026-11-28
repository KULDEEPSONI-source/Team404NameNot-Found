import io
import zipfile
import pytest
from app.security.file_validation import FileValidationError, validate_and_extract_zip, validate_local_directory
from app.security.target_allowlist import TargetValidationError, validate_target_url


def test_target_allowlist_requires_authorization():
    with pytest.raises(TargetValidationError, match="Explicit operator authorization"):
        validate_target_url("http://127.0.0.1:8000/demo-target", ["localhost", "127.0.0.1"], operator_authorized=False)


def test_target_allowlist_blocks_non_localhost_when_restricted():
    with pytest.raises(TargetValidationError, match="localhost-only"):
        validate_target_url(
            "https://example.com",
            ["localhost", "127.0.0.1", "example.com"],
            localhost_only=True,
            operator_authorized=True,
        )


def test_target_allowlist_blocks_metadata_ip():
    with pytest.raises(TargetValidationError, match="blocked"):
        validate_target_url(
            "http://169.254.169.254/latest/meta-data",
            ["169.254.169.254"],
            localhost_only=False,
            operator_authorized=True,
        )


def test_target_allowlist_allows_valid_local_target():
    url = validate_target_url(
        "http://127.0.0.1:8000/demo-target/",
        ["localhost", "127.0.0.1"],
        localhost_only=True,
        operator_authorized=True,
    )
    assert url == "http://127.0.0.1:8000/demo-target/"


def test_zip_validation_rejects_path_traversal():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../../evil.py", "print('bad')")
    with pytest.raises(FileValidationError, match="Path traversal"):
        validate_and_extract_zip(buf.getvalue(), "bad.zip")


def test_local_directory_blocks_missing_path():
    with pytest.raises(FileValidationError):
        validate_local_directory("C:/definitely/nonexistent/bughunter/path/12345")
