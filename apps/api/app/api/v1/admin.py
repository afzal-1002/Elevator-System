from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import (
    ACTIVE_TICKET_STATUSES,
    PERM_AUDIT_READ,
    PERM_BUILDINGS_MANAGE,
    PERM_TECHNICIANS_MANAGE,
    PERM_TICKETS_READ_ALL,
    PERM_USERS_MANAGE,
    REPORT_TYPE_EMERGENCY,
)
from app.core.errors import AppError
from app.database.session import get_db
from app.models import AuditLog, Building, Elevator, Technician, Ticket, User, UserRole
from app.schemas.catalog import (
    AssignBuildingTechnicianRequest,
    AuditLogOut,
    BuildingCreateRequest,
    BuildingDetailOut,
    BuildingOut,
    BuildingTechnicianOut,
    BuildingUpdateRequest,
    ElevatorCreateRequest,
    ElevatorOut,
    ElevatorUpdateRequest,
    StaffCreateRequest,
    TechnicianOut,
    TechnicianUpdateRequest,
)
from app.schemas.common import Page
from app.security.deps import AuthContext, require_permission
from app.services.buildings import BuildingService
from app.services.poster import build_building_poster_pdf
from app.services.staff import StaffService

router = APIRouter(prefix="/admin", tags=["admin"])


def _building_out(building: Building, elevator_count: int = 0) -> BuildingOut:
    return BuildingOut(
        id=building.id,
        name=building.name,
        address=building.address,
        co_op_name=building.co_op_name,
        latitude=building.latitude,
        longitude=building.longitude,
        notes=building.notes,
        is_active=building.is_active,
        elevator_count=elevator_count,
    )


def _technician_out(technician: Technician) -> TechnicianOut:
    user = technician.user
    return TechnicianOut(
        id=technician.id,
        user_id=technician.user_id,
        full_name=user.full_name if user else None,
        email=user.email if user else None,
        phone=user.phone if user else None,
        is_active=technician.is_active,
        is_available=technician.is_available,
        is_on_leave=technician.is_on_leave,
        active_ticket_count=technician.active_ticket_count,
        specialty=technician.specialty,
        latitude=technician.latitude,
        longitude=technician.longitude,
        telegram_username=technician.telegram_username,
        telegram_linked=technician.telegram_chat_id is not None,
    )


@router.get("/buildings", response_model=list[BuildingOut])
async def list_buildings(
    session: AsyncSession = Depends(get_db),
    _: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    rows = list((await session.scalars(select(Building).order_by(Building.name))).all())
    counts = dict(
        (await session.execute(select(Elevator.building_id, func.count()).group_by(Elevator.building_id))).all()
    )
    return [_building_out(b, int(counts.get(b.id, 0))) for b in rows]


@router.post("/buildings", response_model=BuildingOut, status_code=status.HTTP_201_CREATED)
async def create_building(
    payload: BuildingCreateRequest,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    building = await BuildingService(session).create_building(
        name=payload.name,
        address=payload.address,
        co_op_name=payload.co_op_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        notes=payload.notes,
        actor_id=auth.user.id,
    )
    return _building_out(building)


@router.get("/buildings/{building_id}", response_model=BuildingDetailOut)
async def get_building(
    building_id: UUID,
    session: AsyncSession = Depends(get_db),
    _: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    building = await BuildingService(session).building_with_elevators(building_id)
    base = _building_out(building, len(building.elevators))
    technicians = []
    for link in building.technicians:
        user = link.technician.user if link.technician else None
        technicians.append(
            BuildingTechnicianOut(
                technician_id=link.technician_id,
                full_name=user.full_name if user else None,
                email=user.email if user else None,
            )
        )
    return BuildingDetailOut(
        **base.model_dump(), elevators=list(building.elevators), technicians=technicians
    )


@router.patch("/buildings/{building_id}", response_model=BuildingOut)
async def update_building(
    building_id: UUID,
    payload: BuildingUpdateRequest,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    building = await session.get(Building, building_id)
    if building is None:
        raise AppError("NOT_FOUND", "Building not found.", status.HTTP_404_NOT_FOUND)
    building = await BuildingService(session).update_building(
        building,
        name=payload.name,
        address=payload.address,
        co_op_name=payload.co_op_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        notes=payload.notes,
        is_active=payload.is_active,
        actor_id=auth.user.id,
    )
    return _building_out(building)


@router.post("/buildings/{building_id}/elevators", response_model=ElevatorOut, status_code=status.HTTP_201_CREATED)
async def add_elevator(
    building_id: UUID,
    payload: ElevatorCreateRequest,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    building = await session.get(Building, building_id)
    if building is None:
        raise AppError("NOT_FOUND", "Building not found.", status.HTTP_404_NOT_FOUND)
    elevator = await BuildingService(session).add_elevator(
        building, label=payload.label, floor_range=payload.floor_range, actor_id=auth.user.id
    )
    return elevator


@router.patch("/elevators/{elevator_id}", response_model=ElevatorOut)
async def update_elevator(
    elevator_id: UUID,
    payload: ElevatorUpdateRequest,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    elevator = await session.get(Elevator, elevator_id)
    if elevator is None:
        raise AppError("NOT_FOUND", "Elevator not found.", status.HTTP_404_NOT_FOUND)
    elevator = await BuildingService(session).update_elevator(
        elevator, label=payload.label, floor_range=payload.floor_range, is_active=payload.is_active, actor_id=auth.user.id
    )
    return elevator


@router.post(
    "/buildings/{building_id}/technicians",
    response_model=BuildingTechnicianOut,
    status_code=status.HTTP_201_CREATED,
)
async def assign_building_technician(
    building_id: UUID,
    payload: AssignBuildingTechnicianRequest,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    building = await session.get(Building, building_id)
    if building is None:
        raise AppError("NOT_FOUND", "Building not found.", status.HTTP_404_NOT_FOUND)
    technician = await session.get(
        Technician, payload.technician_id, options=[selectinload(Technician.user)]
    )
    if technician is None:
        raise AppError("NOT_FOUND", "Technician not found.", status.HTTP_404_NOT_FOUND)
    await BuildingService(session).assign_technician(building, technician, actor_id=auth.user.id)
    user = technician.user
    return BuildingTechnicianOut(
        technician_id=technician.id,
        full_name=user.full_name if user else None,
        email=user.email if user else None,
    )


@router.delete(
    "/buildings/{building_id}/technicians/{technician_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def unassign_building_technician(
    building_id: UUID,
    technician_id: UUID,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    building = await session.get(Building, building_id)
    if building is None:
        raise AppError("NOT_FOUND", "Building not found.", status.HTTP_404_NOT_FOUND)
    await BuildingService(session).unassign_technician(
        building, technician_id, actor_id=auth.user.id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/buildings/{building_id}/poster.pdf")
async def download_building_poster(
    building_id: UUID,
    session: AsyncSession = Depends(get_db),
    _: AuthContext = Depends(require_permission(PERM_BUILDINGS_MANAGE)),
):
    """The in-cabin poster (one page per elevator, two QR codes each) meant to
    be printed and taped up inside every cabin — see services/poster.py."""
    building = await BuildingService(session).building_with_elevators(building_id)
    if not building.elevators:
        raise AppError(
            "SETUP_INCOMPLETE",
            "Add at least one elevator before generating a poster.",
            status.HTTP_400_BAD_REQUEST,
        )
    pdf_bytes = build_building_poster_pdf(building, list(building.elevators))
    slug = "".join(c if c.isalnum() else "-" for c in building.name.lower())
    slug = slug.strip("-") or "building"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{slug}-poster.pdf"'},
    )


@router.get("/technicians", response_model=list[TechnicianOut])
async def list_technicians(
    session: AsyncSession = Depends(get_db),
    _: AuthContext = Depends(require_permission(PERM_TECHNICIANS_MANAGE)),
):
    rows = (
        await session.scalars(select(Technician).options(selectinload(Technician.user)))
    ).all()
    return [_technician_out(t) for t in rows]


@router.patch("/technicians/{technician_id}", response_model=TechnicianOut)
async def update_technician(
    technician_id: UUID,
    payload: TechnicianUpdateRequest,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_TECHNICIANS_MANAGE)),
):
    technician = await session.get(Technician, technician_id, options=[selectinload(Technician.user)])
    if technician is None:
        raise AppError("NOT_FOUND", "Technician not found.", status.HTTP_404_NOT_FOUND)
    technician = await StaffService(session).update_technician(
        technician,
        is_active=payload.is_active,
        is_available=payload.is_available,
        is_on_leave=payload.is_on_leave,
        latitude=payload.latitude,
        longitude=payload.longitude,
        specialty=payload.specialty,
        telegram_username=payload.telegram_username,
        actor_id=auth.user.id,
    )
    return _technician_out(technician)


@router.post("/staff", status_code=status.HTTP_201_CREATED)
async def create_staff(
    payload: StaffCreateRequest,
    session: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_permission(PERM_USERS_MANAGE)),
):
    user, technician, role_name = await StaffService(session).create_staff(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        phone=payload.phone,
        role_name=payload.role,
        latitude=payload.latitude,
        longitude=payload.longitude,
        specialty=payload.specialty,
        actor_id=auth.user.id,
    )
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": role_name,
        "technician_id": str(technician.id) if technician else None,
    }


@router.get("/staff")
async def list_staff(
    session: AsyncSession = Depends(get_db),
    _: AuthContext = Depends(require_permission(PERM_USERS_MANAGE)),
):
    rows = (
        await session.execute(
            select(User).options(selectinload(User.roles).selectinload(UserRole.role)).order_by(User.full_name)
        )
    ).scalars().all()
    result = []
    for user in rows:
        role_names = [item.role.name for item in user.roles if item.role]
        result.append(
            {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "phone": user.phone,
                "is_active": user.is_active,
                "roles": role_names,
            }
        )
    return result


@router.get("/audit-logs", response_model=Page[AuditLogOut])
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_db),
    _: AuthContext = Depends(require_permission(PERM_AUDIT_READ)),
):
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = (await session.scalars(stmt.offset((page - 1) * page_size).limit(page_size))).all()
    actor_ids = {row.actor_id for row in rows if row.actor_id}
    actors: dict = {}
    if actor_ids:
        actor_rows = (await session.scalars(select(User).where(User.id.in_(actor_ids)))).all()
        actors = {u.id: u.full_name for u in actor_rows}
    items = [
        AuditLogOut(
            id=row.id,
            actor_id=row.actor_id,
            actor_name=actors.get(row.actor_id) if row.actor_id else None,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return Page(items=items, total=int(total or 0), page=page, page_size=page_size)


@router.get("/dashboard")
async def dashboard(
    session: AsyncSession = Depends(get_db),
    _: AuthContext = Depends(require_permission(PERM_TICKETS_READ_ALL)),
):
    open_count = await session.scalar(
        select(func.count()).select_from(Ticket).where(Ticket.status.in_(ACTIVE_TICKET_STATUSES))
    )
    emergency_open = await session.scalar(
        select(func.count()).select_from(Ticket).where(
            Ticket.status.in_(ACTIVE_TICKET_STATUSES), Ticket.report_type == REPORT_TYPE_EMERGENCY
        )
    )
    queued = await session.scalar(select(func.count()).select_from(Ticket).where(Ticket.status == "QUEUED"))
    resolved_today = await session.scalar(
        select(func.count()).select_from(Ticket).where(Ticket.status.in_(["RESOLVED", "CLOSED"]))
    )
    technicians_available = await session.scalar(
        select(func.count()).select_from(Technician).where(
            Technician.is_active.is_(True), Technician.is_available.is_(True), Technician.is_on_leave.is_(False)
        )
    )
    building_count = await session.scalar(select(func.count()).select_from(Building).where(Building.is_active.is_(True)))
    technicians_total = await session.scalar(select(func.count()).select_from(Technician))
    return {
        "open_tickets": int(open_count or 0),
        "emergency_open": int(emergency_open or 0),
        "queued": int(queued or 0),
        "resolved_total": int(resolved_today or 0),
        "technicians_available": int(technicians_available or 0),
        "buildings": int(building_count or 0),
        "technicians_total": int(technicians_total or 0),
    }
