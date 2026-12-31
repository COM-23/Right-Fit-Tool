import os
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    if credentials and credentials.credentials:
        try:
            payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            user_id: str = payload.get("sub")
            user_email: str = (payload.get("email") or "").strip().lower()
            if user_id is None and not user_email:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token does not contain subject.",
                )
            uid_clean = (user_id or "").strip()
            query = await db.execute(select(User).where((User.id == uid_clean) | (func.lower(User.email) == uid_clean.lower())))
            user = query.scalars().first()
            if not user and user_email:
                q_email = await db.execute(select(User).where(func.lower(User.email) == user_email))
                user = q_email.scalars().first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session expired after server restart. Please sign in again.",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            if not user.is_active:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user account.")
            return user
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token.",
            )

    # Production hard-stop: when ENFORCE_AUTH=1/true, never fall back to a default counsellor
    if (os.environ.get("ENFORCE_AUTH") or "").strip().lower() in {"1", "true", "yes", "on"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # For local dev / interactive test sessions without ENFORCE_AUTH, fallback to default active counsellor
    counsellor_query = await db.execute(select(User).where(User.email == "counsellor@learnoverseas.com"))
    default_user = counsellor_query.scalars().first()
    if default_user and default_user.is_active:
        return default_user

    any_user_query = await db.execute(select(User).where(User.is_active == True))
    fallback = any_user_query.scalars().first()
    if fallback:
        return fallback

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication token required.",
        headers={"WWW-Authenticate": "Bearer"},
    )


STAFF_ROLE_ALIASES = {
    "SENIOR_COUNSELLOR", "COUNSELLOR", "BRANCH_MANAGER",
    "ADMISSIONS_OFFICER", "ADVISOR", "ADMIN", "SUPER_ADMIN"
}


def require_roles(*allowed_roles: str):
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_role = (current_user.role or "").upper().strip()
        allowed_upper = {r.upper().strip() for r in allowed_roles}
        # SUPER_ADMIN inherits all ADMIN permissions; enterprise counselor roles map cleanly to COUNSELLOR workflows
        effective_roles = {user_role}
        if user_role == "SUPER_ADMIN":
            effective_roles.update({"ADMIN", "COUNSELLOR", "ADVISOR"})
        elif user_role in {"SENIOR_COUNSELLOR", "BRANCH_MANAGER", "ADMISSIONS_OFFICER", "ADVISOR"}:
            effective_roles.add("COUNSELLOR")

        if effective_roles.isdisjoint(allowed_upper):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User role '{current_user.role}' lacks permission for this action. Required: {allowed_roles}"
            )
        return current_user
    return role_checker
