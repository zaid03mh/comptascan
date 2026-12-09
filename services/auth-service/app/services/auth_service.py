"""Authentication business logic service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.models.invitation import Invitation
from app.models.refresh_token import RefreshToken
from app.models.user import StatutCompte, User
from app.repositories.token_repository import TokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    ActivateAccountRequest,
    CreateInvitationRequest,
    InvitationResponse,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
)
from app.services.password import hash_password, verify_password
from app.services.token_service import (
    create_access_token,
    generate_opaque_token,
    hash_token,
)
from fastapi import HTTPException, status
from shared.logging import get_logger

logger = get_logger(__name__)


class AuthService:
    def __init__(
        self,
        user_repo: UserRepository,
        token_repo: TokenRepository,
    ) -> None:
        self.user_repo = user_repo
        self.token_repo = token_repo

    async def login(self, data: LoginRequest) -> TokenResponse:
        email = data.email.strip().lower()
        user = await self.user_repo.get_by_email(email)

        if not user or not user.hashed_password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Identifiants invalides",
            )

        if not verify_password(data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Identifiants invalides",
            )

        if user.statut == StatutCompte.SUSPENDU:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Compte suspendu. Veuillez contacter votre cabinet comptable.",
            )
        if user.statut == StatutCompte.REVOQUE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Accès révoqué.",
            )

        # Issue tokens
        access_token = create_access_token(
            user_id=user.id,
            cabinet_id=user.cabinet_id,
            role=user.role,
        )

        raw_refresh_token = generate_opaque_token()
        refresh_expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        )

        db_token = RefreshToken(
            cabinet_id=user.cabinet_id,
            user_id=user.id,
            token_hash=hash_token(raw_refresh_token),
            expires_at=refresh_expires_at,
            revoked=False,
        )
        await self.token_repo.create(db_token)

        logger.info(
            "user_logged_in",
            user_id=str(user.id),
            cabinet_id=str(user.cabinet_id),
            role=user.role,
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            role=user.role,
            cabinet_id=user.cabinet_id,
            user_id=user.id,
        )

    async def refresh(self, data: RefreshTokenRequest) -> TokenResponse:
        token_hash = hash_token(data.refresh_token)
        stored_token = await self.token_repo.get_by_hash(token_hash)

        if not stored_token or stored_token.revoked:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token invalide ou révoqué",
            )

        now = datetime.now(timezone.utc)
        if stored_token.expires_at.tzinfo is None:
            # Handle naive datetime
            expires_at = stored_token.expires_at.replace(tzinfo=timezone.utc)
        else:
            expires_at = stored_token.expires_at

        if expires_at <= now:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expiré",
            )

        user = await self.user_repo.get_by_id(stored_token.user_id)
        if not user or user.statut != StatutCompte.ACTIF:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Utilisateur inactif ou introuvable",
            )

        # Rotate refresh token: revoke current, issue new
        await self.token_repo.revoke(stored_token)

        new_access_token = create_access_token(
            user_id=user.id,
            cabinet_id=user.cabinet_id,
            role=user.role,
        )
        new_raw_refresh = generate_opaque_token()
        new_expires_at = now + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)

        new_db_token = RefreshToken(
            cabinet_id=user.cabinet_id,
            user_id=user.id,
            token_hash=hash_token(new_raw_refresh),
            expires_at=new_expires_at,
            revoked=False,
        )
        await self.token_repo.create(new_db_token)

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_raw_refresh,
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            role=user.role,
            cabinet_id=user.cabinet_id,
            user_id=user.id,
        )

    async def logout(self, data: LogoutRequest) -> None:
        token_hash = hash_token(data.refresh_token)
        stored_token = await self.token_repo.get_by_hash(token_hash)
        if stored_token and not stored_token.revoked:
            await self.token_repo.revoke(stored_token)
            logger.info("user_logged_out", user_id=str(stored_token.user_id))

    async def create_invitation(
        self, data: CreateInvitationRequest
    ) -> InvitationResponse:
        email = data.email.strip().lower()
        existing_user = await self.user_repo.get_by_email(email)
        if existing_user and existing_user.hashed_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un utilisateur avec cet email a déjà un compte actif",
            )

        raw_token = generate_opaque_token()
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.INVITATION_TOKEN_EXPIRE_DAYS
        )

        invitation = Invitation(
            cabinet_id=data.cabinet_id,
            email=email,
            token_hash=hash_token(raw_token),
            role=data.role,
            nom=data.nom,
            prenom=data.prenom,
            expires_at=expires_at,
            used=False,
        )
        saved = await self.user_repo.create_invitation(invitation)
        user_id = existing_user.id if existing_user else None

        # Pre-create user in inactive state if not already existing
        if not existing_user:
            user = User(
                cabinet_id=data.cabinet_id,
                email=email,
                role=data.role,
                statut=StatutCompte.ACTIF,
                nom=data.nom,
                prenom=data.prenom,
                hashed_password=None,
            )
            user = await self.user_repo.create(user)
            user_id = user.id

        logger.info(
            "invitation_created",
            email=email,
            cabinet_id=str(data.cabinet_id),
            role=data.role,
        )

        return InvitationResponse(
            id=saved.id,
            user_id=user_id,
            email=saved.email,
            cabinet_id=saved.cabinet_id,
            role=saved.role,
            token=raw_token,
            expires_at=saved.expires_at,
        )

    async def activate_account(self, data: ActivateAccountRequest) -> TokenResponse:
        token_hash = hash_token(data.token)
        invitation = await self.user_repo.get_invitation_by_hash(token_hash)

        if not invitation or invitation.used:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Lien d'activation invalide ou déjà utilisé",
            )

        now = datetime.now(timezone.utc)
        expires_at = (
            invitation.expires_at.replace(tzinfo=timezone.utc)
            if invitation.expires_at.tzinfo is None
            else invitation.expires_at
        )

        if expires_at <= now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Lien d'activation expiré",
            )

        user = await self.user_repo.get_by_email(invitation.email)
        hashed_pwd = hash_password(data.password)

        if user:
            user.hashed_password = hashed_pwd
            user.statut = StatutCompte.ACTIF
            if data.nom:
                user.nom = data.nom
            if data.prenom:
                user.prenom = data.prenom
            await self.user_repo.update(user)
        else:
            user = User(
                cabinet_id=invitation.cabinet_id,
                email=invitation.email,
                role=invitation.role,
                statut=StatutCompte.ACTIF,
                nom=data.nom or invitation.nom,
                prenom=data.prenom or invitation.prenom,
                hashed_password=hashed_pwd,
            )
            user = await self.user_repo.create(user)

        await self.user_repo.mark_invitation_used(invitation)

        # Issue tokens directly
        access_token = create_access_token(
            user_id=user.id,
            cabinet_id=user.cabinet_id,
            role=user.role,
        )
        raw_refresh_token = generate_opaque_token()
        refresh_expires_at = now + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)

        db_token = RefreshToken(
            cabinet_id=user.cabinet_id,
            user_id=user.id,
            token_hash=hash_token(raw_refresh_token),
            expires_at=refresh_expires_at,
            revoked=False,
        )
        await self.token_repo.create(db_token)

        logger.info(
            "account_activated",
            user_id=str(user.id),
            cabinet_id=str(user.cabinet_id),
            email=user.email,
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            role=user.role,
            cabinet_id=user.cabinet_id,
            user_id=user.id,
        )

