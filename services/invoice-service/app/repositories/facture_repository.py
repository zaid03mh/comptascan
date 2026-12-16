"""Repository for Facture, LigneFacture, Extraction and AuditLog."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Sequence

from app.models.audit_log import AuditLog
from app.models.client_access import ClientAccess
from app.models.extraction import Extraction
from app.models.facture import Facture, StatutFacture
from app.models.ligne_facture import LigneFacture
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


class FactureRepository:
    def __init__(self, session: AsyncSession, comptable_user_id: uuid.UUID | None = None) -> None:
        """``comptable_user_id`` : si fourni (utilisateur COMPTABLE), seules les factures de ses
        clients et des clients non affectés sont visibles ; les autres n'existent pas pour lui."""
        self.session = session
        self.comptable_user_id = comptable_user_id

    def _scope(self, stmt):
        if self.comptable_user_id is None:
            return stmt
        clients_des_autres = select(ClientAccess.client_id).where(
            ClientAccess.comptable_user_id.is_not(None),
            ClientAccess.comptable_user_id != self.comptable_user_id,
        )
        return stmt.where(Facture.client_id.not_in(clients_des_autres))

    async def get_by_id(self, facture_id: uuid.UUID) -> Facture | None:
        stmt = (
            select(Facture)
            .where(Facture.id == facture_id)
            .options(
                selectinload(Facture.lignes),
                selectinload(Facture.extractions),
                selectinload(Facture.audit_logs),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_and_cabinet(
        self, facture_id: uuid.UUID, cabinet_id: uuid.UUID
    ) -> Facture | None:
        stmt = (
            select(Facture)
            .where(
                Facture.id == facture_id,
                Facture.cabinet_id == cabinet_id,
            )
            .options(
                selectinload(Facture.lignes),
                selectinload(Facture.extractions),
                selectinload(Facture.audit_logs),
            )
        )
        result = await self.session.execute(self._scope(stmt))
        return result.scalar_one_or_none()

    def _filtered(
        self,
        stmt,
        cabinet_id: uuid.UUID,
        client_id: uuid.UUID | None = None,
        statut: StatutFacture | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
    ):
        stmt = stmt.where(Facture.cabinet_id == cabinet_id)
        if client_id is not None:
            stmt = stmt.where(Facture.client_id == client_id)
        if statut is not None:
            stmt = stmt.where(Facture.statut == statut)
        if start_date is not None:
            stmt = stmt.where(Facture.date_facture >= start_date)
        if end_date is not None:
            stmt = stmt.where(Facture.date_facture <= end_date)
        if search:
            stmt = stmt.where(Facture.fournisseur.ilike(f"%{search}%"))
        return self._scope(stmt)

    async def list_factures(
        self,
        cabinet_id: uuid.UUID,
        client_id: uuid.UUID | None = None,
        statut: StatutFacture | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
        tri: str = "recent",
    ) -> Sequence[Facture]:
        """Factures filtrées ; ``limit`` None = toutes (exports).

        ``tri`` : "recent" (les plus récentes d'abord) ou "risque" (les plus risquées
        d'abord, les pièces pas encore évaluées en dernier).
        """
        query = self._filtered(select(Facture), cabinet_id, client_id, statut, start_date, end_date, search)
        if tri == "risque":
            query = query.order_by(
                Facture.risque_score.desc().nulls_last(), desc(Facture.created_at), desc(Facture.id)
            )
        else:
            query = query.order_by(desc(Facture.created_at), desc(Facture.id))
        if limit is not None:
            query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return result.scalars().all()

    async def count_factures(self, cabinet_id: uuid.UUID, **filters) -> int:
        stmt = self._filtered(select(func.count(Facture.id)), cabinet_id, **filters)
        return (await self.session.execute(stmt)).scalar_one()

    async def stats(self, cabinet_id: uuid.UUID, client_id: uuid.UUID | None = None) -> dict:
        """Compteurs du tableau de bord, calculés en base (indépendants de la pagination)."""
        par_statut = dict(
            (
                await self.session.execute(
                    self._filtered(select(Facture.statut, func.count(Facture.id)), cabinet_id, client_id)
                    .group_by(Facture.statut)
                )
            ).all()
        )
        total_valide = (
            await self.session.execute(
                self._filtered(
                    select(func.coalesce(func.sum(Facture.montant_ttc), 0.0)),
                    cabinet_id, client_id, statut=StatutFacture.VALIDEE,
                )
            )
        ).scalar_one()
        debut_jour = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        aujourdhui = (
            await self.session.execute(
                self._filtered(select(func.count(Facture.id)), cabinet_id, client_id)
                .where(Facture.created_at >= debut_jour)
            )
        ).scalar_one()
        return {
            "par_statut": {str(k.value if hasattr(k, "value") else k): v for k, v in par_statut.items()},
            "total_ttc_valide": round(float(total_valide), 2),
            "recues_aujourdhui": aujourdhui,
        }

    async def create(self, facture: Facture) -> Facture:
        self.session.add(facture)
        await self.session.commit()
        await self.session.refresh(facture)
        return facture

    async def update(self, facture: Facture) -> Facture:
        await self.session.commit()
        await self.session.refresh(facture)
        return facture

    async def add_audit_log(self, log: AuditLog) -> AuditLog:
        self.session.add(log)
        await self.session.commit()
        return log

    async def add_extraction(self, extraction: Extraction) -> Extraction:
        self.session.add(extraction)
        await self.session.commit()
        await self.session.refresh(extraction)
        return extraction

    async def replace_lignes(
        self,
        facture_id: uuid.UUID,
        cabinet_id: uuid.UUID,
        lignes_data: list[dict],
    ) -> list[LigneFacture]:
        # Delete existing lines
        await self.session.execute(
            delete(LigneFacture).where(
                LigneFacture.facture_id == facture_id,
                LigneFacture.cabinet_id == cabinet_id,
            )
        )
        new_lignes = []
        for item in lignes_data:
            ligne = LigneFacture(
                cabinet_id=cabinet_id,
                facture_id=facture_id,
                description=item["description"],
                quantite=item.get("quantite", 1.0),
                prix_unitaire_ht=item["prix_unitaire_ht"],
                taux_tva=item.get("taux_tva", 20.0),
                montant_ttc=item["montant_ttc"],
            )
            self.session.add(ligne)
            new_lignes.append(ligne)

        await self.session.commit()
        return new_lignes

    async def find_duplicate(self, facture: Facture) -> Facture | None:
        """Facture du même client, même fournisseur et même numéro (hors rejetées)."""
        if not facture.numero_facture or not facture.fournisseur:
            return None
        stmt = (
            select(Facture)
            .where(
                Facture.cabinet_id == facture.cabinet_id,
                Facture.client_id == facture.client_id,
                Facture.id != facture.id,
                Facture.statut != StatutFacture.REJETEE,
                func.lower(func.trim(Facture.numero_facture)) == facture.numero_facture.strip().lower(),
                func.lower(func.trim(Facture.fournisseur)) == facture.fournisseur.strip().lower(),
            )
            .order_by(Facture.created_at)
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def set_client_comptable(
        self, client_id: uuid.UUID, cabinet_id: uuid.UUID, comptable_user_id: uuid.UUID | None
    ) -> None:
        access = await self.session.get(ClientAccess, client_id)
        if access is None:
            access = ClientAccess(client_id=client_id, cabinet_id=cabinet_id, statut="ACTIF")
            self.session.add(access)
        elif access.cabinet_id != cabinet_id:
            return
        access.comptable_user_id = comptable_user_id
        await self.session.commit()

    async def get_client_access(self, client_id: uuid.UUID) -> ClientAccess | None:
        return await self.session.get(ClientAccess, client_id)

    async def set_client_access(
        self, client_id: uuid.UUID, cabinet_id: uuid.UUID, statut: str
    ) -> ClientAccess:
        access = await self.session.get(ClientAccess, client_id)
        if access is None:
            access = ClientAccess(client_id=client_id, cabinet_id=cabinet_id, statut=statut)
            self.session.add(access)
        elif access.cabinet_id == cabinet_id:
            access.statut = statut
        await self.session.commit()
        return access
