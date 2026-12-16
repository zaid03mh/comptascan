"""Pydantic schemas for authentication and tokens."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from shared.security import Role


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 900  # 15 minutes in seconds
    role: Role
    cabinet_id: uuid.UUID
    user_id: uuid.UUID


class RefreshTokenRequest(BaseModel):
    # Absent pour le web : le refresh token est alors lu dans le cookie HttpOnly
    refresh_token: str | None = Field(default=None, min_length=1)


class ActivateAccountRequest(BaseModel):
    token: str = Field(min_length=10)
    password: str = Field(min_length=8)
    nom: str | None = None
    prenom: str | None = None


class CreateInvitationRequest(BaseModel):
    email: EmailStr
    # Imposé côté serveur à partir du JWT de l'invitant
    cabinet_id: uuid.UUID | None = None
    role: Role = Role.CLIENT
    nom: str | None = None
    prenom: str | None = None


class InvitationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None = None  # compte pré-créé, à rattacher au client / comptable
    email: EmailStr
    cabinet_id: uuid.UUID
    role: Role
    token: str
    expires_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, min_length=1)


class MessageResponse(BaseModel):
    message: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10)
    password: str = Field(min_length=8)

