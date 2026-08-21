from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class ElevatorOut(ORMModel):
    id: UUID
    building_id: UUID
    label: str
    floor_range: str | None
    code: str
    is_active: bool


class ElevatorCreateRequest(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    floor_range: str | None = Field(default=None, max_length=80)


class ElevatorUpdateRequest(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=80)
    floor_range: str | None = None
    is_active: bool | None = None


class BuildingCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    address: str = Field(min_length=2, max_length=400)
    co_op_name: str | None = Field(default=None, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    notes: str = ""


class BuildingUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    address: str | None = Field(default=None, min_length=2, max_length=400)
    co_op_name: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    notes: str | None = None
    is_active: bool | None = None


class BuildingOut(ORMModel):
    id: UUID
    name: str
    address: str
    co_op_name: str | None
    latitude: float
    longitude: float
    notes: str
    is_active: bool
    elevator_count: int = 0


class BuildingTechnicianOut(BaseModel):
    technician_id: UUID
    full_name: str | None = None
    email: str | None = None


class AssignBuildingTechnicianRequest(BaseModel):
    technician_id: UUID


class BuildingDetailOut(BuildingOut):
    elevators: list[ElevatorOut] = []
    technicians: list[BuildingTechnicianOut] = []


class ElevatorLookupOut(BaseModel):
    """What a QR-code / manually-typed-code scan resolves to — just enough for
    the portal's report form to pre-fill and lock the building/elevator
    picker, nothing an admin-only endpoint would return."""

    elevator_id: UUID
    elevator_label: str
    code: str
    building_id: UUID
    building_name: str
    building_address: str


class TechnicianOut(ORMModel):
    id: UUID
    user_id: UUID
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    is_active: bool
    is_available: bool
    is_on_leave: bool
    active_ticket_count: int
    specialty: str | None
    latitude: float | None
    longitude: float | None
    telegram_username: str | None = None
    telegram_linked: bool = False


class TechnicianUpdateRequest(BaseModel):
    is_active: bool | None = None
    is_available: bool | None = None
    is_on_leave: bool | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    specialty: str | None = None
    # Accepts a bare handle, "@handle", or a full "https://t.me/handle" link —
    # StaffService.update_technician normalizes whichever form is pasted in.
    # An empty string clears it; omit the field entirely to leave it as-is.
    telegram_username: str | None = None


class StaffCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: str
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=40)
    role: str = Field(pattern="^(TECHNICIAN|ADMIN)$")
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    specialty: str | None = Field(default=None, max_length=2000)


class AuditLogOut(ORMModel):
    id: UUID
    actor_id: UUID | None
    actor_name: str | None = None
    action: str
    resource_type: str
    resource_id: str | None
    created_at: datetime
