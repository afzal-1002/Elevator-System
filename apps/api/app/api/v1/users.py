from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import PERM_PROFILE_READ, PERM_PROFILE_UPDATE
from app.database.session import get_db
from app.schemas.common import ProfileUpdateRequest, UserPublic
from app.security.deps import AuthContext, require_permission

router = APIRouter(prefix="/users", tags=["users"])


def _payload(auth: AuthContext) -> UserPublic:
    return UserPublic(
        id=auth.user.id,
        email=auth.user.email,
        full_name=auth.user.full_name,
        phone=auth.user.phone,
        roles=auth.roles,
        permissions=sorted(auth.permissions),
        created_at=auth.user.created_at,
    )


@router.get("/me", response_model=UserPublic)
async def me(auth: AuthContext = Depends(require_permission(PERM_PROFILE_READ))):
    return _payload(auth)


@router.patch("/me", response_model=UserPublic)
async def update_me(
    payload: ProfileUpdateRequest,
    auth: AuthContext = Depends(require_permission(PERM_PROFILE_UPDATE)),
    session: AsyncSession = Depends(get_db),
):
    if payload.full_name:
        auth.user.full_name = payload.full_name
    if payload.phone is not None:
        auth.user.phone = payload.phone
    await session.flush()
    return _payload(auth)
