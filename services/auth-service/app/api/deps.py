"""FastAPI dependencies for auth-service."""

from __future__ import annotations

from typing import Annotated

from app.core.database import get_db
from app.repositories.token_repository import TokenRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from fastapi import Depends
from shared.security import TokenPayload, get_current_user
from sqlalchemy.ext.asyncio import AsyncSession


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserRepository:
    return UserRepository(session)


def get_token_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TokenRepository:
    return TokenRepository(session)


def get_auth_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    token_repo: Annotated[TokenRepository, Depends(get_token_repository)],
) -> AuthService:
    return AuthService(user_repo=user_repo, token_repo=token_repo)


CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]

