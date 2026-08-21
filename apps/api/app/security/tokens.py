from datetime import timedelta
from typing import Any
from uuid import UUID

import jwt

from app.core.config import get_settings
from app.core.ids import utcnow


def create_access_token(user_id: UUID, permissions: list[str], roles: list[str]) -> str:
    settings = get_settings()
    payload = {
        "sub": str(user_id),
        "typ": "access",
        "roles": roles,
        "permissions": permissions,
        "exp": utcnow() + timedelta(minutes=settings.jwt_access_token_expire_minutes),
        "iat": utcnow(),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
