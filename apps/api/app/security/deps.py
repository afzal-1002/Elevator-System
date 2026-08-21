from __future__ import annotations

import secrets
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Request, status
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.errors import AppError
from app.database.session import get_db
from app.models import RolePermission, User, UserRole
from app.security.cookies import ACCESS_COOKIE
from app.security.tokens import decode_token


@dataclass
class AuthContext:
    user: User
    roles: list[str]
    permissions: set[str]


async def load_user_auth(session: AsyncSession, user_id: UUID) -> AuthContext:
    result = await session.execute(
        select(User)
        .options(
            selectinload(User.roles).selectinload(UserRole.role),
            selectinload(User.technician),
        )
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppError("UNAUTHORIZED", "Authentication required.", status.HTTP_401_UNAUTHORIZED)
    role_ids = [item.role_id for item in user.roles]
    roles = [item.role.name for item in user.roles]
    perm_rows = await session.execute(
        select(RolePermission)
        .options(selectinload(RolePermission.permission))
        .where(RolePermission.role_id.in_(role_ids or [UUID(int=0)]))
    )
    permissions = {row.permission.code for row in perm_rows.scalars()}
    return AuthContext(user=user, roles=roles, permissions=permissions)


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> AuthContext:
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth.split(" ", 1)[1]
    if not token:
        raise AppError("UNAUTHORIZED", "Authentication required.", status.HTTP_401_UNAUTHORIZED)
    try:
        payload = decode_token(token)
    except InvalidTokenError as exc:
        raise AppError("UNAUTHORIZED", "Invalid or expired token.", status.HTTP_401_UNAUTHORIZED) from exc
    if payload.get("typ") != "access":
        raise AppError("UNAUTHORIZED", "Invalid token type.", status.HTTP_401_UNAUTHORIZED)
    return await load_user_auth(session, UUID(payload["sub"]))


def require_permission(code: str):
    async def _checker(auth: AuthContext = Depends(get_current_user)) -> AuthContext:
        if code not in auth.permissions:
            raise AppError("FORBIDDEN", "You do not have permission to perform this action.", status.HTTP_403_FORBIDDEN)
        return auth

    return _checker


async def require_bot_secret(request: Request) -> None:
    """Gate for the /api/v1/bot/* router — those endpoints act on behalf of a
    technician from an unauthenticated Telegram chat, so there's no staff JWT
    to check. apps/bot sends this on every call instead. Fails closed: no
    secret configured means the whole router 401s, not "open"."""
    expected = get_settings().bot_internal_secret
    provided = request.headers.get("x-bot-secret")
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise AppError("UNAUTHORIZED", "Invalid bot credentials.", status.HTTP_401_UNAUTHORIZED)
