"""Repository for Facture, LigneFacture, Extraction and AuditLog."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Sequence

from app.models.audit_log import AuditLog
from app.models.client_access import ClientAccess
from app.models.extraction import Extraction
from app.models.facture import Facture, StatutFacture
from app.models.ligne_facture import LigneFacture
from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


class FactureRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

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
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_factures(
        self,
        cabinet_id: uuid.UUID,
        client_id: uuid.UUID | None = None,
        statut: StatutFacture | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        search: str | None = None,
    ) -> Sequence[Facture]:
        query = select(Facture).where(Facture.cabinet_id == cabinet_id)

        if client_id is not None:
            query = query.where(Facture.client_id == client_id)
        if statut is not None:
            query = query.where(Facture.statut == statut)
        if start_date is not None:
            query = query.where(Facture.date_facture >= start_date)
        if end_date is not None:
            query = query.where(Facture.date_facture <= end_date)
        if search:
            query = query.where(Facture.fournisseur.ilike(f"%{search}%"))

        query = query.order_by(desc(Facture.created_at))
        result = await self.session.execute(query)
        return result.scalars().all()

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
