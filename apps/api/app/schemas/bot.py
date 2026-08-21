from uuid import UUID

from pydantic import BaseModel, Field


class BotLinkTechnicianRequest(BaseModel):
    telegram_username: str = Field(min_length=1, max_length=80)
    chat_id: int


class BotLinkTechnicianOut(BaseModel):
    technician_id: UUID
    full_name: str | None = None


class BotTicketActionRequest(BaseModel):
    chat_id: int
    note: str | None = None


class BotTicketActionOut(BaseModel):
    ticket_id: UUID
    public_number: str
    status: str
    status_label: str
