from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class TicketSequence(Base):
    __tablename__ = "ticket_sequences"

    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class Ticket(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A service report against one elevator. No login exists to create or own
    one — a resident is anonymous, identified only by which building/elevator
    they picked and (optionally) a callback phone number. The ticket's own
    unguessable id is what lets them track it afterwards (see api/v1/tracking.py)."""

    __tablename__ = "tickets"

    public_number: Mapped[str] = mapped_column(String(24), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    report_type: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    issue_type: Mapped[str | None] = mapped_column(String(32))
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    building_id: Mapped[UUID] = mapped_column(ForeignKey("buildings.id"), index=True, nullable=False)
    elevator_id: Mapped[UUID] = mapped_column(ForeignKey("elevators.id"), index=True, nullable=False)
    reporter_phone: Mapped[str | None] = mapped_column(String(40))
    assigned_technician_id: Mapped[UUID | None] = mapped_column(ForeignKey("technicians.id"), index=True)
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    on_site_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    progress_note: Mapped[str | None] = mapped_column(Text)
    rejection_reason: Mapped[str | None] = mapped_column(String(240))

    images: Mapped[list["TicketImage"]] = relationship(back_populates="ticket", cascade="all, delete-orphan")
    events: Mapped[list["TicketEvent"]] = relationship(back_populates="ticket", cascade="all, delete-orphan")


class TicketImage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "ticket_images"

    ticket_id: Mapped[UUID] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True)
    storage_key: Mapped[str] = mapped_column(String(400), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(80), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(32), default="report", nullable=False)

    ticket: Mapped[Ticket] = relationship(back_populates="images")


class TicketEvent(UUIDPrimaryKeyMixin, Base):
    """The status timeline — this is what powers the public tracking page's
    "help is coming" / "technician arrived" / "resolved" updates, as well as
    the backoffice ticket history."""

    __tablename__ = "ticket_events"

    ticket_id: Mapped[UUID] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    old_status: Mapped[str | None] = mapped_column(String(32))
    new_status: Mapped[str | None] = mapped_column(String(32))
    # Null for system-driven events (automatic dispatch) — there's no user to
    # attribute those to.
    performed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    ticket: Mapped[Ticket] = relationship(back_populates="events")
