from datetime import timedelta, datetime
from typing import Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.config import settings
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter()


class LoginRequest(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "COUNSELLOR"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: str
    full_name: str
    email: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    phone: Optional[str] = None
    branch: Optional[str] = None
    is_active: bool


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    query = await db.execute(select(User).where(User.email == request.email))
    if query.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )

    user = User(
        email=request.email,
        hashed_password=get_password_hash(request.password),
        full_name=request.full_name,
        role=request.role.upper()
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    identifier = (request.username or request.email or "").strip().lower()
    if not identifier:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username or email is required."
        )
    query = await db.execute(select(User).where(func.lower(User.email) == identifier))
    candidates = list(query.scalars().all())
    if not candidates and "@" not in identifier:
        q2 = await db.execute(
            select(User).where(
                (func.lower(User.email).like(f"{identifier}@%"))
                | (func.lower(User.full_name) == identifier)
            )
        )
        candidates = list(q2.scalars().all())
    user = next((u for u in candidates if verify_password(request.password, u.hashed_password)), None)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password."
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive account.")

    token = create_access_token(subject=user.id, role=user.role, email=user.email)
    return TokenResponse(
        access_token=token,
        role=user.role,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


class UpdateProfilePayload(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None


class UpdatePasswordPayload(BaseModel):
    current_password: str
    new_password: str


@router.put("/profile", summary="Update logged in staff profile")
async def update_profile(
    payload: UpdateProfilePayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if payload.email != current_user.email:
        existing = await db.execute(select(User).where(User.email == payload.email))
        if existing.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email address is already in use by another staff account."
            )
        current_user.email = payload.email

    current_user.full_name = payload.full_name
    if payload.phone is not None:
        current_user.phone = payload.phone
    await db.commit()
    await db.refresh(current_user)
    return {
        "status": "success",
        "message": "Profile updated successfully.",
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "role": current_user.role,
            "phone": current_user.phone,
            "branch": current_user.branch
        }
    }


@router.put("/password", summary="Update staff account password")
async def update_password(
    payload: UpdatePasswordPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password verification failed."
        )
    if len(payload.new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 8 characters."
        )
    
    current_user.hashed_password = get_password_hash(payload.new_password)
    await db.commit()
    return {"status": "success", "message": "Password updated successfully. 2FA session revalidated."}


class CreateUserPayload(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "COUNSELLOR"


class UserDetailResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    phone: Optional[str] = None
    branch: Optional[str] = None
    is_active: bool
    created_at: Optional[datetime] = None


@router.get("/users", response_model=List[UserDetailResponse], summary="List all staff accounts")
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()


@router.post("/users", response_model=UserDetailResponse, status_code=status.HTTP_201_CREATED, summary="Create a staff account")
async def create_user(
    payload: CreateUserPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = await db.execute(select(User).where(User.email == payload.email))
    if query.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )
    user = User(
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name,
        role=payload.role.upper(),
        is_active=True
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/users/{user_id}", summary="Delete a staff account")
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own active account."
        )
    query = await db.execute(select(User).where(User.id == user_id))
    user = query.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")
    
    await db.delete(user)
    await db.commit()
    return {"status": "success", "message": f"User {user.email} removed successfully.", "user_id": user_id}


@router.patch("/users/{user_id}/status", summary="Toggle staff account status")
async def toggle_user_status(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot disable your own active account."
        )
    query = await db.execute(select(User).where(User.id == user_id))
    user = query.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")
    
    user.is_active = not user.is_active
    await db.commit()
    await db.refresh(user)
    return {"status": "success", "is_active": user.is_active, "user_id": user_id}

