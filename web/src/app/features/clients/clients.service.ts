import { Injectable, inject } from '@angular/core';
import { Observable, map, switchMap } from 'rxjs';
import { ApiService } from '../../core/services/api.service';
import { Client, ClientCreatePayload, ClientUpdatePayload, StatutAcces } from '../../core/models/client.model';
import { InvitationResponse } from '../../core/models/cabinet.model';
import { Role } from '../../core/models/user.model';

export interface ClientCreationResult {
  client: Client;
  invitation: InvitationResponse;
}

@Injectable({
  providedIn: 'root'
})
export class ClientsService {
  private api = inject(ApiService);

  getClients(params?: { statut?: StatutAcces; comptable_id?: string }): Observable<Client[]> {
    return this.api.get<Client[]>('/api/clients', params);
  }

  getClientById(id: string): Observable<Client> {
    return this.api.get<Client>(`/api/clients/${id}`);
  }

  /**
   * Crée le compte utilisateur CLIENT (invitation) puis le dossier client rattaché à ce compte.
   * Le dossier reprend l'id du compte : c'est ce qui permet à l'app mobile d'envoyer ses factures.
   */
  createClientWithInvitation(payload: ClientCreatePayload): Observable<ClientCreationResult> {
    return this.api.post<InvitationResponse>('/api/auth/invite', {
      email: payload.email_contact,
      role: Role.CLIENT,
      nom: payload.nom
    }).pipe(
      switchMap(invitation =>
        this.api.post<Client>('/api/clients', { ...payload, user_id: invitation.user_id ?? undefined }).pipe(
          map(client => ({ client, invitation }))
        )
      )
    );
  }

  updateClient(id: string, client: ClientUpdatePayload): Observable<Client> {
    return this.api.put<Client>(`/api/clients/${id}`, client);
  }

  updateStatut(id: string, statut: StatutAcces, motif?: string): Observable<Client> {
    return this.api.patch<Client>(`/api/clients/${id}/statut`, { statut, motif });
  }
}
