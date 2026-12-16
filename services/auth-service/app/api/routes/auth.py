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
    ForgotPasswordRequest,
    LogoutRequest,
    MessageResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.schemas.user import UserRead
from app.services.auth_service import AuthService
from app.core.login_throttle import login_throttle, reset_throttle
from app.core import refresh_cookie
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from shared.security import Role, require_role

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Connexion utilisateur",
)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Authentifie un utilisateur et retourne un access_token JWT RS256 et un refresh_token.

    Trop d'échecs pour un e-mail ou une IP → 429 temporaire (protection contre la force brute).
    """
    email = data.email.strip().lower()
    # Traefik écrase X-Real-Ip avec l'adresse réelle du client (non falsifiable par celui-ci)
    ip = request.headers.get("x-real-ip") or (request.client.host if request.client else None)
    login_throttle.check(email, ip)
    try:
        tokens = await auth_service.login(data)
    except HTTPException as exc:
        if exc.status_code == status.HTTP_401_UNAUTHORIZED:
            login_throttle.record_failure(email, ip)
        raise
    login_throttle.record_success(email)
    return refresh_cookie.deliver(request, response, tokens)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rafraîchissement des tokens",
)
async def refresh(
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    data: RefreshTokenRequest | None = None,
) -> TokenResponse:
    """Renouvelle l'access token à partir d'un refresh token valide (avec rotation du refresh token).

    Le refresh token vient du corps (mobile) ou du cookie HttpOnly (web).
    """
    token = refresh_cookie.read(request, data.refresh_token if data else None)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expirée")
    try:
        tokens = await auth_service.refresh(RefreshTokenRequest(refresh_token=token))
    except HTTPException:
        refresh_cookie.clear(response)
        raise
    return refresh_cookie.deliver(request, response, tokens)


@router.post(
    "/activate",
    response_model=TokenResponse,
    summary="Activation d'un compte invité",
)
async def activate(
    data: ActivateAccountRequest,
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Active le compte d'un client invité avec son token d'invitation et définit son mot de passe."""
    return refresh_cookie.deliver(request, response, await auth_service.activate_account(data))


@router.post(
    "/password/forgot",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Mot de passe oublié : envoie un lien de réinitialisation par e-mail",
)
async def forgot_password(
    data: ForgotPasswordRequest,
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    """Réponse identique que l'adresse corresponde ou non à un compte (pas d'énumération)."""
    email = data.email.strip().lower()
    ip = request.headers.get("x-real-ip") or (request.client.host if request.client else None)
    reset_throttle.check(email, ip)
    reset_throttle.record_failure(email, ip)  # chaque demande compte
    await auth_service.request_password_reset(data)
    return MessageResponse(
        message="Si un compte actif correspond à cette adresse, un e-mail de réinitialisation vient d'être envoyé."
    )


@router.post(
    "/password/reset",
    response_model=MessageResponse,
    summary="Choisir un nouveau mot de passe à partir du lien reçu par e-mail",
)
async def reset_password(
    data: ResetPasswordRequest,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    await auth_service.reset_password(data)
    # Toutes les sessions sont fermées : on efface aussi le cookie de ce navigateur
    refresh_cookie.clear(response)
    return MessageResponse(message="Mot de passe modifié. Vous pouvez vous connecter.")


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Déconnexion",
)
async def logout(
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    data: LogoutRequest | None = None,
) -> MessageResponse:
    """Révoque le refresh token actif (corps ou cookie) et efface le cookie."""
    token = refresh_cookie.read(request, data.refresh_token if data else None)
    if token:
        await auth_service.logout(LogoutRequest(refresh_token=token))
    refresh_cookie.clear(response)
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
