"""Authentication endpoints for the LedgerLens AI console."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.application.dtos.auth import AuthUser, LoginRequest, LoginResponse
from app.security import create_access_token, require_auth, verify_password
from app.settings import get_settings

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest) -> LoginResponse:
    settings = get_settings()
    if body.username != settings.admin_username or not verify_password(body.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid username or password")

    token = create_access_token(subject=body.username, role="admin")
    return LoginResponse(
        access_token=token,
        expires_in=settings.auth_token_ttl_minutes * 60,
        user=AuthUser(username=body.username, role="admin"),
    )


@router.get("/me", response_model=AuthUser)
async def me(claims: dict = Depends(require_auth)) -> AuthUser:
    return AuthUser(username=str(claims.get("sub") or "operator"), role=str(claims.get("role") or "admin"))
