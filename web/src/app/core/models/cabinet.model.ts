// Modèles alignés sur cabinet-service (app/schemas/cabinet.py, comptable.py)
import { Role } from './user.model';

export interface Comptable {
  id: string;
  cabinet_id: string;
  user_id: string;
  email: string;
  nom: string;
  prenom: string;
  telephone?: string | null;
  role: Role;
  actif: boolean;
  created_at: string;
  updated_at: string;
}

export interface ComptableCreatePayload {
  user_id: string;
  email: string;
  nom: string;
  prenom: string;
  telephone?: string | null;
  role: Role;
}

/** Réponse de POST /api/auth/invite */
export interface InvitationResponse {
  id: string;
  user_id: string | null;
  email: string;
  cabinet_id: string;
  role: Role;
  token: string;
  expires_at: string;
}
