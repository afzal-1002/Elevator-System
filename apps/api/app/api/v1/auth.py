from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.common import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    UserPublic,
)
from app.security.cookies import REFRESH_COOKIE, clear_auth_cookies, set_auth_cookies
from app.security.deps import AuthContext, load_user_auth
from app.services.auth import AuthenticationService

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_payload(auth: AuthContext) -> UserPublic:
    return UserPublic(
        id=auth.user.id,
        email=auth.user.email,
        full_name=auth.user.full_name,
        phone=auth.user.phone,
        roles=auth.roles,
        permissions=sorted(auth.permissions),
        created_at=auth.user.created_at,
    )


@router.post("/login", response_model=UserPublic)
async def login(payload: LoginRequest, request: Request, response: Response, session: AsyncSession = Depends(get_db)):
    service = AuthenticationService(session)
    user, access, refresh = await service.login(
        payload.email,
        payload.password,
        request.headers.get("user-agent"),
        request.client.host if request.client else None,
    )
    set_auth_cookies(response, access, refresh)
    auth = await load_user_auth(session, user.id)
    return _user_payload(auth)


@router.post("/refresh", response_model=MessageResponse)
async def refresh(request: Request, response: Response, session: AsyncSession = Depends(get_db)):
    token = request.cookies.get(REFRESH_COOKIE)
    service = AuthenticationService(session)
    _, access, refresh_token = await service.refresh(
        token or "",
        request.headers.get("user-agent"),
        request.client.host if request.client else None,
    )
    set_auth_cookies(response, access, refresh_token)
    return MessageResponse(message="Session refreshed")


@router.post("/logout", response_model=MessageResponse)
async def logout(request: Request, response: Response, session: AsyncSession = Depends(get_db)):
    await AuthenticationService(session).logout(request.cookies.get(REFRESH_COOKIE))
    clear_auth_cookies(response)
    return MessageResponse(message="Logged out")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(payload: ForgotPasswordRequest, session: AsyncSession = Depends(get_db)):
    token = await AuthenticationService(session).request_password_reset(payload.email)
    details = {"dev_token": token} if token else {}
    return MessageResponse(message="If the account exists, a reset token was issued.", details=details)


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(payload: ResetPasswordRequest, session: AsyncSession = Depends(get_db)):
    await AuthenticationService(session).reset_password(payload.token, payload.password)
    return MessageResponse(message="Password updated")
