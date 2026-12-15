// Modèles alignés sur cabinet-service (app/schemas/client.py)

export enum StatutAcces {
  ACTIF = 'ACTIF',
  SUSPENDU = 'SUSPENDU',
  REVOQUE = 'REVOQUE'
}

export interface Client {
  id: string;
  cabinet_id: string;
  comptable_affecte_id?: string | null;
  nom: string;
  ice?: string | null;
  identifiant_fiscal?: string | null;
  registre_commerce?: string | null;
  forme_juridique?: string | null;
  email_contact: string;
  telephone?: string | null;
  adresse?: string | null;
  code_postal?: string | null;
  ville?: string | null;
  statut: StatutAcces;
  motif_suspension?: string | null;
  suspended_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ClientCreatePayload {
  nom: string;
  email_contact: string;
  ice?: string | null;
  identifiant_fiscal?: string | null;
  registre_commerce?: string | null;
  telephone?: string | null;
  /** Fiche du collaborateur affecté (réservé à l'administrateur du cabinet) */
  comptable_affecte_id?: string | null;
  /** Compte utilisateur CLIENT créé par l'invitation (POST /api/auth/invite) */
  user_id?: string;
}

export interface ClientUpdatePayload {
  nom?: string;
  ice?: string | null;
  identifiant_fiscal?: string | null;
  registre_commerce?: string | null;
  email_contact?: string;
  telephone?: string | null;
  comptable_affecte_id?: string | null;
}
