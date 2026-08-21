from __future__ import annotations

from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ROLE_ADMIN, ROLE_TECHNICIAN
from app.core.errors import AppError
from app.models import Role, Technician, User, UserRole
from app.security.passwords import hash_password
from app.services.audit import AuditService

STAFF_ROLES = {ROLE_TECHNICIAN, ROLE_ADMIN}


def normalize_telegram_username(value: str) -> str | None:
    """Accepts a bare handle, "@handle", or a full "https://t.me/handle" (or
    "t.me/handle") link — whatever an admin pastes in — and reduces it to the
    bare lowercase handle Telegram itself compares case-insensitively, since
    that's what apps/bot matches against the sender's own username."""
    handle = value.strip()
    for prefix in ("https://t.me/", "http://t.me/", "t.me/"):
        if handle.lower().startswith(prefix):
            handle = handle[len(prefix):]
            break
    handle = handle.lstrip("@").strip()
    return handle.lower() or None


class StaffService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit = AuditService(session)

    async def create_staff(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
        phone: str | None,
        role_name: str,
        latitude: float | None,
        longitude: float | None,
        specialty: str | None,
        actor_id: UUID,
    ) -> tuple[User, Technician | None, str]:
        if role_name not in STAFF_ROLES:
            raise AppError("INVALID_ROLE", "Staff must be a technician or admin.")
        existing = await self.session.scalar(select(User).where(User.email == email.lower()))
        if existing:
            raise AppError("EMAIL_TAKEN", "An account with this email already exists.", status.HTTP_409_CONFLICT)
        role = await self.session.scalar(select(Role).where(Role.name == role_name))
        if role is None:
            raise AppError("SETUP_INCOMPLETE", f"Role {role_name} is not configured.")
        user = User(email=email.lower(), password_hash=hash_password(password), full_name=full_name.strip(), phone=phone)
        self.session.add(user)
        await self.session.flush()
        self.session.add(UserRole(user_id=user.id, role_id=role.id))
        technician = None
        if role_name == ROLE_TECHNICIAN:
            technician = Technician(
                user_id=user.id,
                latitude=latitude,
                longitude=longitude,
                specialty=specialty.strip() if specialty else None,
            )
            self.session.add(technician)
            await self.session.flush()
        await self.audit.record("staff.create", "user", str(user.id), actor_id, {"role": role_name, "email": user.email})
        return user, technician, role_name

    async def update_technician(
        self,
        technician: Technician,
        *,
        is_active: bool | None,
        is_available: bool | None,
        is_on_leave: bool | None,
        latitude: float | None,
        longitude: float | None,
        specialty: str | None,
        telegram_username: str | None,
        actor_id: UUID,
    ) -> Technician:
        if is_active is not None:
            technician.is_active = is_active
        if is_available is not None:
            technician.is_available = is_available
        if is_on_leave is not None:
            technician.is_on_leave = is_on_leave
        if latitude is not None:
            technician.latitude = latitude
        if longitude is not None:
            technician.longitude = longitude
        if specialty is not None:
            technician.specialty = specialty.strip() or None
        if telegram_username is not None:
            normalized = normalize_telegram_username(telegram_username)
            if normalized != technician.telegram_username:
                if normalized is not None:
                    taken = await self.session.scalar(
                        select(Technician).where(
                            Technician.telegram_username == normalized,
                            Technician.id != technician.id,
                        )
                    )
                    if taken is not None:
                        raise AppError(
                            "TELEGRAM_USERNAME_TAKEN",
                            "Another technician is already using that Telegram username.",
                            status.HTTP_409_CONFLICT,
                        )
                # The username changed (or was cleared) — any previously
                # linked chat belonged to whoever it used to point at, so it
                # no longer applies. The new/updated technician links it
                # themselves next time they message the bot.
                technician.telegram_username = normalized
                technician.telegram_chat_id = None
        await self.audit.record("technician.update", "technician", str(technician.id), actor_id)
        return technician
