from uuid import UUID

from sqlalchemy import Boolean, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Building(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A housing co-op building the service team maintains elevators in.
    Added by an admin — residents only ever pick from this list, never type
    a free-form address, so a report always lands on a real building."""

    __tablename__ = "buildings"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    address: Mapped[str] = mapped_column(String(400), nullable=False)
    co_op_name: Mapped[str | None] = mapped_column(String(200))
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    elevators: Mapped[list["Elevator"]] = relationship(back_populates="building", cascade="all, delete-orphan")
    technicians: Mapped[list["BuildingTechnician"]] = relationship(
        back_populates="building", cascade="all, delete-orphan"
    )


class Elevator(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One elevator cabin within a building — a building with two elevators
    has two of these, so a report always points at a specific cabin.

    `code` is a short, unique, human-typeable id (auto-generated when the
    elevator is created — see BuildingService.add_elevator) printed under the
    QR codes on the in-cabin poster, and used as the ?code= query param that
    lets the portal's report form skip straight past the building/elevator
    picker when someone scans it."""

    __tablename__ = "elevators"

    building_id: Mapped[UUID] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    floor_range: Mapped[str | None] = mapped_column(String(80))
    code: Mapped[str] = mapped_column(String(4), unique=True, index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    building: Mapped[Building] = relationship(back_populates="elevators")


class BuildingTechnician(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A technician dedicated to a building — when set, DispatchService tries
    this building's own technicians before falling back to the general pool,
    so a resident's report goes straight to the person who actually knows
    that building whenever one is available."""

    __tablename__ = "building_technicians"
    __table_args__ = (UniqueConstraint("building_id", "technician_id", name="uq_building_technician"),)

    building_id: Mapped[UUID] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), index=True, nullable=False)
    technician_id: Mapped[UUID] = mapped_column(ForeignKey("technicians.id", ondelete="CASCADE"), index=True, nullable=False)

    building: Mapped[Building] = relationship(back_populates="technicians")
    technician: Mapped["Technician"] = relationship()
