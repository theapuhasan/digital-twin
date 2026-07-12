"""Local filesystem object storage (Phase 0-2). Swap this module for a MinIO/S3
client in Phase 3 - callers only depend on save_bytes()/path_for()/read_bytes(),
not on the filesystem directly."""

import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
STORAGE_ROOT = REPO_ROOT / "data" / "storage"


def save_bytes(data: bytes, *, prefix: str, ext: str) -> str:
    """Save bytes under data/storage/<prefix>/<uuid>.<ext>, return the storage key."""
    key = f"{prefix}/{uuid.uuid4()}.{ext.lstrip('.')}"
    path = STORAGE_ROOT / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return key


def path_for(key: str) -> Path:
    return STORAGE_ROOT / key


def read_bytes(key: str) -> bytes:
    return path_for(key).read_bytes()
