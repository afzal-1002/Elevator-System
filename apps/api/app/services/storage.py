from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from uuid import uuid4

import aiofiles

from app.core.config import get_settings


@dataclass
class StoredObject:
    key: str
    url: str
    size_bytes: int


class ObjectStorage(Protocol):
    async def save(self, data: bytes, filename: str, content_type: str) -> StoredObject: ...

    async def read(self, key: str) -> bytes | None: ...

    def public_url(self, key: str) -> str: ...


class LocalFileStorage:
    def __init__(self, root: str | None = None) -> None:
        settings = get_settings()
        self.root = Path(root or settings.upload_dir)
        self.root.mkdir(parents=True, exist_ok=True)

    async def save(self, data: bytes, filename: str, content_type: str) -> StoredObject:
        suffix = Path(filename).suffix.lower() or ".bin"
        key = f"{uuid4().hex}{suffix}"
        path = self.root / key
        async with aiofiles.open(path, "wb") as handle:
            await handle.write(data)
        return StoredObject(key=key, url=self.public_url(key), size_bytes=len(data))

    async def read(self, key: str) -> bytes | None:
        path = self.root / key
        if not path.is_file():
            return None
        async with aiofiles.open(path, "rb") as handle:
            return await handle.read()

    def public_url(self, key: str) -> str:
        return f"/api/v1/files/{key}"
