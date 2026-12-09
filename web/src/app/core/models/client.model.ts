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
  siren?: string | null;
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
  siren?: string | null;
  telephone?: string | null;
  /** Compte utilisateur CLIENT créé par l'invitation (POST /api/auth/invite) */
  user_id?: string;
}

export interface ClientUpdatePayload {
  nom?: string;
  siren?: string | null;
  email_contact?: string;
  telephone?: string | null;
  comptable_affecte_id?: string | null;
}
