"""Authentication routes (login, refresh, activate, logout, invite, me)."""

from __future__ import annotations

import uuid
from typing import Annotated

from app.api.deps import CurrentUser, get_auth_service, get_user_repository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    ActivateAccountRequest,
    CreateInvitationRequest,
    InvitationResponse,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshTokenRequest,
    TokenResponse,
)
from app.schemas.user import UserRead
from app.services.auth_service import AuthService
from fastapi import APIRouter, Depends, HTTPException, status
from shared.security import Role, require_role

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Connexion utilisateur",
)
async def login(
    data: LoginRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Authentifie un utilisateur et retourne un access_token JWT RS256 et un refresh_token."""
    return await auth_service.login(data)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rafraîchissement des tokens",
)
async def refresh(
    data: RefreshTokenRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Renouvelle l'access token à partir d'un refresh token valide (avec rotation du refresh token)."""
    return await auth_service.refresh(data)


@router.post(
    "/activate",
    response_model=TokenResponse,
    summary="Activation d'un compte invité",
)
async def activate(
    data: ActivateAccountRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Active le compte d'un client invité avec son token d'invitation et définit son mot de passe."""
    return await auth_service.activate_account(data)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Déconnexion",
)
async def logout(
    data: LogoutRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    """Révoque le refresh token actif."""
    await auth_service.logout(data)
    return MessageResponse(message="Déconnexion réussie")


@router.post(
    "/invite",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer une invitation client ou comptable",
    dependencies=[require_role(Role.ADMIN_CABINET, Role.COMPTABLE)],
)
async def invite(
    data: CreateInvitationRequest,
    current_user: CurrentUser,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> InvitationResponse:
    """Génère un token d'invitation pour un nouveau client (réservé aux comptables et admins)."""
    # On n'invite que dans son propre cabinet
    data.cabinet_id = uuid.UUID(current_user.cabinet_id)
    if current_user.role != Role.ADMIN_CABINET:
        # Un comptable ne peut inviter que des clients (pas d'élévation de privilèges)
        if data.role != Role.CLIENT:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Seul un administrateur du cabinet peut inviter un collaborateur",
            )

    return await auth_service.create_invitation(data)


@router.get(
    "/me",
    response_model=UserRead,
    summary="Profil de l'utilisateur connecté",
)
async def get_me(
    current_user: CurrentUser,
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
) -> UserRead:
    """Retourne les informations du profil de l'utilisateur connecté."""
    user = await user_repo.get_by_id(uuid.UUID(current_user.sub))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    return UserRead.model_validate(user)
