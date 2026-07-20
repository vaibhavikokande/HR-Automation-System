import re
import uuid
from pathlib import Path

from app.core.config import get_settings

_SAFE_NAME = re.compile(r"[^A-Za-z0-9_\-]+")


def _slugify(value: str) -> str:
    return _SAFE_NAME.sub("_", value).strip("_") or "untitled"


class LocalStorage:
    """File storage abstraction. Local-disk implementation today; swap for an
    S3-backed implementation later without touching callers (STORAGE_BACKEND)."""

    def __init__(self) -> None:
        settings = get_settings()
        self.root = Path(settings.LOCAL_STORAGE_DIR)
        self.root.mkdir(parents=True, exist_ok=True)

    def job_dir(self, job_title: str, job_id: uuid.UUID) -> Path:
        directory = self.root / "Recruitment" / f"{_slugify(job_title)}_{job_id}"
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def save_jd(self, job_title: str, job_id: uuid.UUID, filename: str, content: bytes) -> str:
        directory = self.job_dir(job_title, job_id)
        ext = Path(filename).suffix
        path = directory / f"JD{ext}"
        path.write_bytes(content)
        return str(path)

    def save_resume(self, job_title: str, job_id: uuid.UUID, index: int, filename: str, content: bytes) -> str:
        directory = self.job_dir(job_title, job_id)
        ext = Path(filename).suffix
        path = directory / f"Candidate_{index:03d}{ext}"
        path.write_bytes(content)
        return str(path)


_storage: LocalStorage | None = None


def get_storage() -> LocalStorage:
    global _storage
    if _storage is None:
        _storage = LocalStorage()
    return _storage
