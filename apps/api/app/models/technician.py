from uuid import UUID

from sqlalchemy import BigInteger, Boolean, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Technician(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A field technician on the elevator service team. One pool services
    every building — there's no per-department split, so dispatch is just
    "nearest available technician", with emergencies jumping the queue."""

    __tablename__ = "technicians"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_on_leave: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    active_ticket_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Current/home base location, used to find the nearest technician to a
    # building — updated as often as the team is comfortable sharing it.
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    specialty: Mapped[str | None] = mapped_column(String(2000))
    # Set by an admin from the backoffice (bare handle, no "@"/"t.me/" — see
    # StaffService.update_technician for the normalization). telegram_chat_id
    # is filled in automatically the first time this technician messages the
    # bot — Telegram gives no way to message someone who hasn't already
    # started a conversation with the bot, so a username alone isn't enough
    # to send anything; see apps/bot/app/handlers.py::start.
    telegram_username: Mapped[str | None] = mapped_column(String(80), unique=True, index=True)
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger, unique=True, index=True)

    user: Mapped["User"] = relationship(back_populates="technician")
