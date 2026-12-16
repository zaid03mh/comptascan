// Modèles alignés sur les schémas Pydantic de invoice-service (app/schemas/facture.py)

export enum StatutFacture {
  RECUE = 'RECUE',
  OCR_EN_COURS = 'OCR_EN_COURS',
  A_VALIDER = 'A_VALIDER',
  VALIDEE = 'VALIDEE',
  REJETEE = 'REJETEE',
  ECHEC_EXTRACTION = 'ECHEC_EXTRACTION'
}

export interface LigneFacture {
  id?: string;
  description: string;
  quantite: number;
  prix_unitaire_ht: number;
  taux_tva: number;
  montant_ttc: number;
}

export interface Extraction {
  id: string;
  facture_id: string;
  raw_text: string;
  confidence_score: number;
  donnees_extraites: Record<string, unknown>;
  created_at: string;
}

/** Élément de liste (GET /api/factures) */
export interface FactureListItem {
  id: string;
  cabinet_id: string;
  client_id: string;
  statut: StatutFacture;
  filename: string;
  fournisseur?: string | null;
  numero_facture?: string | null;
  date_facture?: string | null;
  montant_ttc?: number | null;
  devise: string;
  categorie?: string | null;
  doublon_de?: string | null;
  /** Score de risque 0-100 (null tant que la pièce n'a pas été lue) */
  risque_score?: number | null;
  /** Raisons du score, la plus lourde d'abord */
  risque_motifs?: string[];
  risque_niveau?: RisqueNiveau;
  created_at: string;
}

export type RisqueNiveau = 'FAIBLE' | 'MOYEN' | 'ELEVE' | 'INCONNU';

/** Détail complet (GET /api/factures/:id) */
export interface Facture extends FactureListItem {
  storage_path: string;
  mime_type: string;
  image_url?: string | null;
  date_echeance?: string | null;
  montant_ht?: number | null;
  montant_tva?: number | null;
  mode_paiement?: string | null;
  validee_par?: string | null;
  validee_le?: string | null;
  motif_rejet?: string | null;
  motif_echec?: string | null;
  doublon_de?: string | null;
  updated_at: string;
  lignes: LigneFacture[];
  extractions: Extraction[];
}

/** PUT /api/factures/:id */
export interface FactureCorrectionPayload {
  fournisseur?: string | null;
  numero_facture?: string | null;
  date_facture?: string | null;
  date_echeance?: string | null;
  montant_ht?: number | null;
  montant_tva?: number | null;
  montant_ttc?: number | null;
  devise?: string;
  categorie?: string | null;
  mode_paiement?: string | null;
  lignes?: LigneFacture[];
}

/** POST /api/factures/:id/valider */
export interface FactureValiderPayload {
  action: 'VALIDER' | 'REJETER';
  motif_rejet?: string;
}
