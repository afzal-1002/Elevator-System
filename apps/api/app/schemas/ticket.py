from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.core.constants import ISSUE_TYPES, REPORT_TYPES
from app.schemas.common import ORMModel


class TicketCreateRequest(BaseModel):
    building_id: UUID
    elevator_id: UUID
    report_type: str = Field(pattern="^(" + "|".join(REPORT_TYPES) + ")$")
    issue_type: str | None = None
    description: str = Field(default="", max_length=4000)
    # Optional — never required. A resident can submit with nothing but the
    # building/elevator/report type picked; this is only for a callback.
    reporter_phone: str | None = Field(default=None, max_length=40)

    @model_validator(mode="after")
    def _issue_type_matches_report_type(self) -> "TicketCreateRequest":
        if self.report_type == "NORMAL":
            if not self.issue_type or self.issue_type not in ISSUE_TYPES:
                raise ValueError("A normal report needs a valid issue type.")
            if len(self.description.strip()) < 5:
                raise ValueError("Please describe the issue in a few words.")
        else:
            # Emergency reports don't need an issue type — "someone is stuck"
            # is implied by report_type alone.
            self.issue_type = None
        return self


class TicketImageOut(ORMModel):
    id: UUID
    url: str
    content_type: str
    kind: str
    width: int | None
    height: int | None


class TicketEventOut(ORMModel):
    model_config = {"from_attributes": True, "populate_by_name": True}
    id: UUID
    event_type: str
    old_status: str | None
    new_status: str | None
    created_at: datetime
    metadata_json: dict = Field(validation_alias="metadata_json", serialization_alias="metadata")


class TicketSummary(ORMModel):
    id: UUID
    public_number: str
    status: str
    status_label: str
    report_type: str
    issue_type: str | None
    issue_type_label: str | None
    description: str
    building_id: UUID
    building_name: str | None = None
    elevator_id: UUID
    elevator_label: str | None = None
    reporter_phone: str | None = None
    created_at: datetime


class TicketDetail(TicketSummary):
    images: list[TicketImageOut] = []
    assigned_technician_id: UUID | None = None
    assigned_technician_name: str | None = None
    assigned_at: datetime | None = None
    on_site_at: datetime | None = None
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    progress_note: str | None = None
    rejection_reason: str | None = None
    events: list[TicketEventOut] = []


class TicketTrackingOut(BaseModel):
    """What an anonymous reporter sees on the public tracking page — the
    ticket's own id is the only "credential", so this deliberately excludes
    anything a stranger who guessed/leaked a link shouldn't see (no phone
    number, no internal notes, no technician identity beyond a first name)."""

    public_number: str
    status: str
    status_label: str
    report_type: str
    issue_type_label: str | None
    building_name: str
    elevator_label: str
    technician_first_name: str | None = None
    created_at: datetime
    assigned_at: datetime | None = None
    on_site_at: datetime | None = None
    resolved_at: datetime | None = None
    timeline: list[TicketEventOut] = []


class AssignTechnicianRequest(BaseModel):
    technician_id: UUID
    reason: str | None = None


class ResolveTicketRequest(BaseModel):
    note: str | None = Field(default=None, max_length=2000)


class CancelTicketRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=240)


class TicketListFilters(BaseModel):
    status: str | None = None
    report_type: str | None = None
    building_id: UUID | None = None
    technician_id: UUID | None = None
    q: str | None = None
