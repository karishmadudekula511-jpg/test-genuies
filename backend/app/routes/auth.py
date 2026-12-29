"""Authentication routes (register, login, profile) using JWT tokens."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.utils.auth import create_access_token, decode_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=60)
    email: str = Field(..., min_length=4, max_length=200)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(default="QA Engineer", min_length=1, max_length=150)


class LoginRequest(BaseModel):
    username_or_email: str = Field(..., min_length=2, max_length=200)
    password: str = Field(..., min_length=1, max_length=128)


class PasswordResetRequest(BaseModel):
    username_or_email: str = Field(..., min_length=2, max_length=200)


class PasswordResetConfirm(BaseModel):
    reset_token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=6, max_length=128)


def get_optional_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Return the authenticated User if a valid Bearer token is provided, else None."""
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    claims = decode_access_token(token)
    if not claims or "sub" not in claims or claims.get("purpose") == "password_reset":
        return None
    return db.query(User).filter(User.id == int(claims["sub"])).first()


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
    }


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    username = payload.username.strip()
    email = payload.email.strip().lower()
    if db.query(User).filter((User.username == username) | (User.email == email)).first():
        raise HTTPException(status_code=400, detail="Username or email already registered.")

    user = User(
        username=username,
        email=email,
        full_name=payload.full_name.strip(),
        role="qa_engineer",
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": str(user.id), "username": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.username_or_email.strip()
    user = db.query(User).filter((User.username == ident) | (User.email == ident.lower())).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials.")

    token = create_access_token({"sub": str(user.id), "username": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.get("/me")
def get_me(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token.")
    token = authorization.split(" ", 1)[1].strip()
    claims = decode_access_token(token)
    if not claims or "sub" not in claims:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")
    user = db.query(User).filter(User.id == int(claims["sub"])).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")
    return {"user": _serialize_user(user)}


@router.post("/request-reset")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    ident = payload.username_or_email.strip()
    user = db.query(User).filter((User.username == ident) | (User.email == ident.lower())).first()
    if not user:
        raise HTTPException(status_code=404, detail="No account found matching that username or email.")
    reset_token = create_access_token(
        {"sub": str(user.id), "purpose": "password_reset"},
        expires_minutes=15,
    )
    return {
        "message": "Password reset token generated (valid for 15 minutes).",
        "reset_token": reset_token,
        "username": user.username,
    }


@router.post("/reset-password")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    claims = decode_access_token(payload.reset_token.strip())
    if not claims or claims.get("purpose") != "password_reset" or "sub" not in claims:
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")
    user = db.query(User).filter(User.id == int(claims["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"reset": True, "message": "Password updated successfully. You can now sign in."}
