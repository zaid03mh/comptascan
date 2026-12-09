export enum Role {
  ADMIN_CABINET = 'ADMIN_CABINET',
  COMPTABLE = 'COMPTABLE',
  CLIENT = 'CLIENT'
}

export enum StatutCompte {
  ACTIF = 'ACTIF',
  SUSPENDU = 'SUSPENDU',
  REVOQUE = 'REVOQUE'
}

export interface User {
  id: string;
  email: string;
  cabinet_id: string;
  role: Role;
  statut: StatutCompte;
  nom?: string;
  prenom?: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  role: Role;
  cabinet_id: string;
  user_id: string;
}

