from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, timedelta
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.ids import utcnow
from app.models import EmailToken, RefreshSession, User
from app.security.passwords import hash_password, verify_password
from app.security.tokens import create_access_token


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class AuthenticationService:
    """Staff sign-in only — this is the only kind of account the system has.
    Residents reporting or tracking an issue never authenticate at all."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def login(self, email: str, password: str, user_agent: str | None, ip: str | None) -> tuple[User, str, str]:
        user = await self.session.scalar(select(User).where(User.email == email.lower()))
        if user is None or not verify_password(password, user.password_hash):
            raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            raise AppError("ACCOUNT_DISABLED", "This account has been suspended.", status.HTTP_403_FORBIDDEN)
        user.last_login_at = utcnow()
        access, refresh = await self._issue_session(user, user_agent, ip)
        return user, access, refresh

    async def logout(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        session = await self.session.scalar(
            select(RefreshSession).where(RefreshSession.token_hash == _hash_token(refresh_token))
        )
        if session and session.revoked_at is None:
            session.revoked_at = utcnow()

    async def refresh(self, refresh_token: str, user_agent: str | None, ip: str | None) -> tuple[User, str, str]:
        session = await self.session.scalar(
            select(RefreshSession).where(RefreshSession.token_hash == _hash_token(refresh_token))
        )
        if session is None or session.revoked_at is not None:
            raise AppError("INVALID_REFRESH", "Refresh token is invalid.", status.HTTP_401_UNAUTHORIZED)
        # See _consume_email_token for why this normalizes tzinfo before comparing.
        expires_at = session.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at < utcnow():
            raise AppError("INVALID_REFRESH", "Refresh token is invalid.", status.HTTP_401_UNAUTHORIZED)
        session.revoked_at = utcnow()
        user = await self.session.get(User, session.user_id)
        if user is None or not user.is_active:
            raise AppError("UNAUTHORIZED", "Authentication required.", status.HTTP_401_UNAUTHORIZED)
        return user, *(await self._issue_session(user, user_agent, ip))

    async def request_password_reset(self, email: str) -> str | None:
        user = await self.session.scalar(select(User).where(User.email == email.lower()))
        if user is None:
            return None
        return await self._issue_email_token(user.id, "reset_password")

    async def reset_password(self, token: str, password: str) -> None:
        record = await self._consume_email_token(token, "reset_password")
        user = await self.session.get(User, record.user_id)
        if user is None:
            raise AppError("NOT_FOUND", "User not found.", status.HTTP_404_NOT_FOUND)
        user.password_hash = hash_password(password)
        sessions = await self.session.scalars(select(RefreshSession).where(RefreshSession.user_id == user.id))
        for item in sessions:
            if item.revoked_at is None:
                item.revoked_at = utcnow()

    async def issue_tokens_for(self, user: User, user_agent: str | None, ip: str | None) -> tuple[str, str]:
        return await self._issue_session(user, user_agent, ip)

    async def _issue_session(self, user: User, user_agent: str | None, ip: str | None) -> tuple[str, str]:
        from app.security.deps import load_user_auth

        auth = await load_user_auth(self.session, user.id)
        access = create_access_token(user.id, sorted(auth.permissions), auth.roles)
        raw_refresh = secrets.token_urlsafe(48)
        self.session.add(
            RefreshSession(
                user_id=user.id,
                token_hash=_hash_token(raw_refresh),
                expires_at=utcnow() + timedelta(days=30),
                user_agent=user_agent,
                ip_address=ip,
            )
        )
        return access, raw_refresh

    async def _issue_email_token(self, user_id: UUID, purpose: str) -> str:
        raw = secrets.token_urlsafe(32)
        self.session.add(
            EmailToken(
                user_id=user_id,
                token_hash=_hash_token(raw),
                purpose=purpose,
                expires_at=utcnow() + timedelta(hours=24),
            )
        )
        return raw

    async def _consume_email_token(self, token: str, purpose: str) -> EmailToken:
        record = await self.session.scalar(
            select(EmailToken).where(EmailToken.token_hash == _hash_token(token), EmailToken.purpose == purpose)
        )
        if record is None or record.used_at is not None:
            raise AppError("INVALID_TOKEN", "This token is invalid or has expired.", status.HTTP_400_BAD_REQUEST)
        # SQLite (used in tests) doesn't preserve tzinfo on round-trip even for
        # DateTime(timezone=True) columns, so expires_at can come back naive
        # while utcnow() is always aware; Postgres doesn't have this problem,
        # but normalize either way rather than assume.
        expires_at = record.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at < utcnow():
            raise AppError("INVALID_TOKEN", "This token is invalid or has expired.", status.HTTP_400_BAD_REQUEST)
        record.used_at = utcnow()
        return record
