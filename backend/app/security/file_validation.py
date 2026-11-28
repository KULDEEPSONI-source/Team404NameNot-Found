import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import List
from app.config import settings


class FileValidationError(ValueError):
    """Raised when an uploaded archive or local path fails security validation."""


IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "dist",
    "build",
    ".next",
    ".idea",
}

TEXT_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".conf", ".env", ".txt", ".md", ".html",
    ".sql", ".sh", ".ps1", ".dockerfile",
}


def validate_local_directory(path_str: str) -> Path:
    """Ensure a local directory path is valid, exists, and is not a sensitive OS root."""
    if not path_str or not path_str.strip():
        raise FileValidationError("Directory path cannot be empty.")

    raw = Path(path_str.strip())
    try:
        resolved = raw.resolve(strict=True)
    except OSError as exc:
        raise FileValidationError(f"Directory does not exist or cannot be accessed: {path_str}") from exc

    if not resolved.is_dir():
        raise FileValidationError(f"Target path is not a directory: {resolved}")

    # Prevent scanning filesystem root or Windows system folders
    if resolved == resolved.anchor or str(resolved) == resolved.drive + os.sep:
        raise FileValidationError("Scanning a filesystem root directory is not permitted.")

    lower_str = str(resolved).lower()
    blocked_prefixes = [
        "c:\\windows",
        "c:\\program files",
        "c:\\program files (x86)",
        "/bin",
        "/sbin",
        "/usr",
        "/etc",
        "/system",
    ]
    for prefix in blocked_prefixes:
        if lower_str == prefix or lower_str.startswith(prefix + os.sep):
            raise FileValidationError(f"Scanning protected OS directory '{resolved}' is not permitted.")

    return resolved


def validate_and_extract_zip(zip_bytes: bytes, filename: str) -> Path:
    """Safely validate a ZIP archive against size/bomb/traversal limits and extract to a temp dir."""
    if not filename or not filename.lower().endswith(".zip"):
        raise FileValidationError("Only .zip archives are supported.")

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(zip_bytes) == 0:
        raise FileValidationError("Uploaded ZIP file is empty.")
    if len(zip_bytes) > max_bytes:
        raise FileValidationError(
            f"ZIP archive exceeds maximum allowed size of {settings.max_upload_size_mb} MB."
        )

    temp_root = Path(tempfile.mkdtemp(prefix="bughunter_src_"))
    archive_path = temp_root / "upload.zip"
    extract_dir = temp_root / "extracted"
    extract_dir.mkdir(parents=True, exist_ok=True)

    try:
        archive_path.write_bytes(zip_bytes)
        if not zipfile.is_zipfile(archive_path):
            raise FileValidationError("Uploaded file is not a valid ZIP archive.")

        max_uncompressed = settings.max_uncompressed_size_mb * 1024 * 1024
        total_uncompressed = 0

        with zipfile.ZipFile(archive_path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > settings.max_zip_files:
                raise FileValidationError(
                    f"Archive contains too many entries ({len(infos)} > {settings.max_zip_files})."
                )

            for info in infos:
                # Reject symlinks (POSIX mode 0o120000 stored in external_attr >> 16)
                unix_mode = (info.external_attr >> 16) & 0o170000
                if unix_mode == 0o120000:
                    raise FileValidationError(f"Symbolic links are not permitted in archives: {info.filename}")

                member_path = Path(info.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    raise FileValidationError(f"Path traversal detected in archive member: {info.filename}")

                total_uncompressed += info.file_size
                if total_uncompressed > max_uncompressed:
                    raise FileValidationError(
                        f"Uncompressed archive size exceeds limit of {settings.max_uncompressed_size_mb} MB."
                    )

                target_path = (extract_dir / member_path).resolve()
                if not str(target_path).startswith(str(extract_dir.resolve())):
                    raise FileValidationError(f"Unsafe extraction path rejected: {info.filename}")

                if info.is_dir():
                    target_path.mkdir(parents=True, exist_ok=True)
                else:
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info, "r") as src, open(target_path, "wb") as dst:
                        shutil.copyfileobj(src, dst)

        archive_path.unlink(missing_ok=True)
        return extract_dir
    except Exception:
        shutil.rmtree(temp_root, ignore_errors=True)
        raise


def list_scannable_files(root_dir: Path, max_files: int = 500) -> List[Path]:
    """List source/config files inside root_dir while skipping ignored directories and binaries."""
    files: List[Path] = []
    root_resolved = root_dir.resolve()

    for dirpath, dirnames, filenames in os.walk(root_resolved):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.startswith(".venv")]
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.is_symlink():
                continue
            ext = fpath.suffix.lower()
            if ext in TEXT_EXTENSIONS or fname.lower() in {"dockerfile", "requirements.txt", ".env", ".env.example"}:
                try:
                    if fpath.stat().st_size <= 1_000_000:
                        files.append(fpath)
                except OSError:
                    continue
            if len(files) >= max_files:
                return files
    return files
