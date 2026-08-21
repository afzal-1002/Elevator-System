from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.constants import (
    ISSUE_TYPE_LABELS,
    ISSUE_TYPES,
    PERM_TICKETS_ASSIGN,
    PERM_TICKETS_MANAGE,
    PERM_TICKETS_READ_ALL,
    PERM_TICKETS_READ_ASSIGNED,
    PERM_TICKETS_UPDATE_ASSIGNED,
    REPORT_TYPES,
    STATUS_TRACKING_LABEL,
)
from app.core.errors import AppError
from app.database.session import get_db
from app.models import Building, Elevator, Technician, Ticket, TicketImage, User
from app.schemas.common import Page
from app.schemas.ticket import (
    AssignTechnicianRequest,
    CancelTicketRequest,
    ResolveTicketRequest,
    TicketDetail,
    TicketSummary,
    TicketTrackingOut,
)
from app.security.deps import AuthContext, require_permission
from app.services.image_analysis import analyze_image
from app.services.storage import LocalFileStorage
from app.services.ticket import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])
storage = LocalFileStorage()


def _status_label(status_code: str) -> str:
    return STATUS_TRACKING_LABEL.get(status_code, status_code)


async def _summary(session: AsyncSession, ticket: Ticket) -> TicketSummary:
    building = await session.get(Building, ticket.building_id)
    elevator = await session.get(Elevator, ticket.elevator_id)
    return TicketSummary(
        id=ticket.id,
        public_number=ticket.public_number,
        status=ticket.status,
        status_label=_status_label(ticket.status),
        report_type=ticket.report_type,
        issue_type=ticket.issue_type,
        issue_type_label=ISSUE_TYPE_LABELS.get(ticket.issue_type) if ticket.issue_type else None,
        description=ticket.description,
        building_id=ticket.building_id,
        building_name=building.name if building else None,
        elevator_id=ticket.elevator_id,
        elevator_label=elevator.label if elevator else None,
        reporter_phone=ticket.reporter_phone,
        created_at=ticket.created_at,
    )


async def _detail(session: AsyncSession, ticket: Ticket) -> TicketDetail:
    summary = await _summary(session, ticket)
    technician_name = None
    if ticket.assigned_technician_id:
        technician = await session.get(Technician, ticket.assigned_technician_id)
        if technician:
            tech_user = await session.get(User, technician.user_id)
            technician_name = tech_user.full_name if tech_user else None
    return TicketDetail(
        **summary.model_dump(),
        images=ticket.images,
        assigned_technician_id=ticket.assigned_technician_id,
        assigned_technician_name=technician_name,
        assigned_at=ticket.assigned_at,
        on_site_at=ticket.on_site_at,
        resolved_at=ticket.resolved_at,
        closed_at=ticket.closed_at,
        progress_note=ticket.progress_note,
        rejection_reason=ticket.rejection_reason,
        events=ticket.events,
    )


@router.post("", response_model=TicketDetail, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    building_id: UUID = Form(...),
    elevator_id: UUID = Form(...),
    report_type: str = Form(...),
    issue_type: str | None = Form(default=None),
    description: str = Form(default=""),
    reporter_phone: str | None = Form(default=None),
    images_upload: list[UploadFile] = File(default=[], alias="images"),
    session: AsyncSession = Depends(get_db),
):
    # Deliberately unauthenticated — see Ticket's docstring. Anyone can report
    # an issue, including someone who scanned nothing and just picked their
    # building from the list; there is no account to require.
    if report_type not in REPORT_TYPES:
        raise AppError("VALIDATION_ERROR", "Unknown report type.")
    if report_type == "NORMAL":
        if not issue_type or issue_type not in ISSUE_TYPES:
            raise AppError("VALIDATION_ERROR", "Please choose what's wrong.")
        if len(description.strip()) < 5:
            raise AppError("VALIDATION_ERROR", "Please describe the issue in a few words.")
    else:
        issue_type = None

    building = await session.get(Building, building_id)
    if building is None or not building.is_active:
        raise AppError("NOT_FOUND", "This building could not be found.", status.HTTP_404_NOT_FOUND)
    elevator = await session.get(Elevator, elevator_id)
    if elevator is None or not elevator.is_active or elevator.building_id != building.id:
        raise AppError("NOT_FOUND", "This elevator could not be found.", status.HTTP_404_NOT_FOUND)

    settings = get_settings()
    uploads = [f for f in images_upload if f.filename]
    if len(uploads) > 6:
        raise AppError("TOO_MANY_IMAGES", "You can attach up to 6 photos.")
    stored_images = []
    for upload in uploads:
        data = await upload.read()
        if len(data) > settings.max_upload_bytes:
            raise AppError("FILE_TOO_LARGE", "Image exceeds the maximum upload size.")
        analysis = analyze_image(data, upload.content_type)
        stored = await storage.save(data, upload.filename or "report.jpg", analysis.content_type)
        stored_images.append((stored, analysis))

    service = TicketService(session)
    ticket = await service.create_ticket(
        building_id=building.id,
        elevator_id=elevator.id,
        report_type=report_type,
        issue_type=issue_type,
        description=description.strip(),
        reporter_phone=reporter_phone.strip() if reporter_phone else None,
        latitude=building.latitude,
        longitude=building.longitude,
    )
    for stored, analysis in stored_images:
        session.add(
            TicketImage(
                ticket_id=ticket.id,
                storage_key=stored.key,
                url=stored.url,
                content_type=analysis.content_type,
                size_bytes=analysis.size_bytes,
                width=analysis.width,
                height=analysis.height,
                sha256=analysis.sha256,
                kind="report",
            )
        )
    await session.flush()
    ticket = await service.get_ticket(ticket.id)
    return await _detail(session, ticket)


@router.get("/track/{ticket_id}", response_model=TicketTrackingOut)
async def track_ticket(ticket_id: UUID, session: AsyncSession = Depends(get_db)):
    """Public, unauthenticated — the ticket id itself (an unguessable UUID,
    handed back only to whoever submitted it and never listed anywhere
    public) is the only thing that gates this. See TicketTrackingOut for
    exactly what's safe to expose here."""
    result = await session.execute(
        select(Ticket).options(selectinload(Ticket.events)).where(Ticket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    if ticket is None:
        raise AppError("NOT_FOUND", "We couldn't find that report.", status.HTTP_404_NOT_FOUND)
    building = await session.get(Building, ticket.building_id)
    elevator = await session.get(Elevator, ticket.elevator_id)
    technician_first_name = None
    if ticket.assigned_technician_id:
        technician = await session.get(Technician, ticket.assigned_technician_id)
        if technician:
            tech_user = await session.get(User, technician.user_id)
            if tech_user:
                technician_first_name = tech_user.full_name.split(" ")[0]
    return TicketTrackingOut(
        public_number=ticket.public_number,
        status=ticket.status,
        status_label=_status_label(ticket.status),
        report_type=ticket.report_type,
        issue_type_label=ISSUE_TYPE_LABELS.get(ticket.issue_type) if ticket.issue_type else None,
        building_name=building.name if building else "",
        elevator_label=elevator.label if elevator else "",
        technician_first_name=technician_first_name,
        created_at=ticket.created_at,
        assigned_at=ticket.assigned_at,
        on_site_at=ticket.on_site_at,
        resolved_at=ticket.resolved_at,
        timeline=ticket.events,
    )


@router.get("", response_model=Page[TicketSummary])
async def list_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    report_type: str | None = None,
    building_id: UUID | None = None,
    technician_id: UUID | None = None,
    q: str | None = None,
    auth: AuthContext = Depends(require_permission(PERM_TICKETS_READ_ASSIGNED)),
    session: AsyncSession = Depends(get_db),
):
    service = TicketService(session)
    stmt = select(Ticket)
    if PERM_TICKETS_READ_ALL not in auth.permissions:
        if auth.user.technician:
            stmt = stmt.where(Ticket.assigned_technician_id == auth.user.technician.id)
        else:
            stmt = stmt.where(Ticket.id.is_(None))
    stmt = service.apply_filters(
        stmt, status=status_filter, report_type=report_type, building_id=building_id, technician_id=technician_id, q=q
    )
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = (
        await session.scalars(
            stmt.order_by(Ticket.report_type.asc(), Ticket.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    items = [await _summary(session, ticket) for ticket in rows]
    return Page(items=items, total=int(total or 0), page=page, page_size=page_size)


@router.get("/{ticket_id}", response_model=TicketDetail)
async def get_ticket(
    ticket_id: UUID,
    auth: AuthContext = Depends(require_permission(PERM_TICKETS_READ_ASSIGNED)),
    session: AsyncSession = Depends(get_db),
):
    ticket = await TicketService(session).get_ticket(ticket_id)
    if PERM_TICKETS_READ_ALL not in auth.permissions:
        if not auth.user.technician or ticket.assigned_technician_id != auth.user.technician.id:
            raise AppError("FORBIDDEN", "You cannot view this ticket.", status.HTTP_403_FORBIDDEN)
    return await _detail(session, ticket)


@router.post("/{ticket_id}/on-site", response_model=TicketDetail)
async def mark_on_site(
    ticket_id: UUID,
    auth: AuthContext = Depends(require_permission(PERM_TICKETS_UPDATE_ASSIGNED)),
    session: AsyncSession = Depends(get_db),
):
    service = TicketService(session)
    ticket = await service.get_ticket(ticket_id)
    if PERM_TICKETS_READ_ALL not in auth.permissions and (
        not auth.user.technician or ticket.assigned_technician_id != auth.user.technician.id
    ):
        raise AppError("FORBIDDEN", "This ticket is not assigned to you.", status.HTTP_403_FORBIDDEN)
    await service.mark_on_site(ticket, auth.user.id)
    return await _detail(session, await service.get_ticket(ticket.id))


@router.post("/{ticket_id}/resolve", response_model=TicketDetail)
async def resolve_ticket(
    ticket_id: UUID,
    payload: ResolveTicketRequest,
    auth: AuthContext = Depends(require_permission(PERM_TICKETS_UPDATE_ASSIGNED)),
    session: AsyncSession = Depends(get_db),
):
    service = TicketService(session)
    ticket = await service.get_ticket(ticket_id)
    if PERM_TICKETS_READ_ALL not in auth.permissions and (
        not auth.user.technician or ticket.assigned_technician_id != auth.user.technician.id
    ):
        raise AppError("FORBIDDEN", "This ticket is not assigned to you.", status.HTTP_403_FORBIDDEN)
    await service.resolve(ticket, auth.user.id, payload.note)
    return await _detail(session, await service.get_ticket(ticket.id))


@router.post("/{ticket_id}/assign", response_model=TicketDetail)
async def assign_ticket(
    ticket_id: UUID,
    payload: AssignTechnicianRequest,
    auth: AuthContext = Depends(require_permission(PERM_TICKETS_ASSIGN)),
    session: AsyncSession = Depends(get_db),
):
    service = TicketService(session)
    ticket = await service.get_ticket(ticket_id)
    technician = await session.get(Technician, payload.technician_id)
    if technician is None:
        raise AppError("NOT_FOUND", "Technician not found.", status.HTTP_404_NOT_FOUND)
    await service.assign_technician(ticket, technician, auth.user.id, payload.reason or "manual")
    await service.audit.record(
        "ticket.assign", "ticket", str(ticket.id), auth.user.id, {"technician_id": str(technician.id)}
    )
    return await _detail(session, await service.get_ticket(ticket.id))


@router.post("/{ticket_id}/cancel", response_model=TicketDetail)
async def cancel_ticket(
    ticket_id: UUID,
    payload: CancelTicketRequest,
    auth: AuthContext = Depends(require_permission(PERM_TICKETS_MANAGE)),
    session: AsyncSession = Depends(get_db),
):
    service = TicketService(session)
    ticket = await service.get_ticket(ticket_id)
    await service.cancel(ticket, auth.user.id, payload.reason)
    return await _detail(session, await service.get_ticket(ticket.id))


@router.post("/{ticket_id}/close", response_model=TicketDetail)
async def close_ticket(
    ticket_id: UUID,
    auth: AuthContext = Depends(require_permission(PERM_TICKETS_MANAGE)),
    session: AsyncSession = Depends(get_db),
):
    service = TicketService(session)
    ticket = await service.get_ticket(ticket_id)
    await service.close(ticket, auth.user.id)
    return await _detail(session, await service.get_ticket(ticket.id))
