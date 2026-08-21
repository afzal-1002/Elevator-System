from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.core.config import get_settings
from app.core.errors import AppError

router = APIRouter(tags=["files"])


@router.get("/files/{key}")
async def get_file(key: str):
    if "/" in key or "\\" in key or ".." in key:
        raise AppError("NOT_FOUND", "File not found.", 404)
    path = Path(get_settings().upload_dir) / key
    if not path.exists():
        raise AppError("NOT_FOUND", "File not found.", 404)
    return FileResponse(path)
