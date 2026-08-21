from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError

from app.core.errors import AppError

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


@dataclass
class ImageAnalysis:
    content_type: str
    size_bytes: int
    width: int | None
    height: int | None
    sha256: str


def analyze_image(data: bytes, content_type: str | None) -> ImageAnalysis:
    ctype = (content_type or "").lower()
    if ctype not in ALLOWED_CONTENT_TYPES:
        raise AppError("INVALID_IMAGE", "Only JPEG, PNG, or WEBP photos are accepted.")
    width = height = None
    try:
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
    except UnidentifiedImageError:
        raise AppError("INVALID_IMAGE", "This file could not be read as an image.") from None
    return ImageAnalysis(
        content_type=ctype,
        size_bytes=len(data),
        width=width,
        height=height,
        sha256=hashlib.sha256(data).hexdigest(),
    )
