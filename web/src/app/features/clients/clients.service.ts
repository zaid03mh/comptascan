import { Injectable, inject } from '@angular/core';
import { Observable, map, of, switchMap, catchError } from 'rxjs';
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

  private demoClients: Client[] = [
    {
      id: 'cli-00000000-0000-0000-0000-000000000001',
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      nom: 'SAS Boulangerie Saint-Honoré',
      siren: '847921004',
      email_contact: 'dirigeant@boulangerie-sthonore.fr',
      telephone: '+33 6 12 34 56 78',
      statut: StatutAcces.ACTIF,
      created_at: new Date(Date.now() - 30 * 86400000).toISOString(),
      updated_at: new Date(Date.now() - 30 * 86400000).toISOString()
    },
    {
      id: 'cli-00000000-0000-0000-0000-000000000002',
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      nom: 'SARL Menuiserie Dubois',
      siren: '512398741',
      email_contact: 'pierre@menuiseriedubois.fr',
      telephone: '+33 6 98 76 54 32',
      statut: StatutAcces.ACTIF,
      created_at: new Date(Date.now() - 15 * 86400000).toISOString(),
      updated_at: new Date(Date.now() - 15 * 86400000).toISOString()
    },
    {
      id: 'cli-00000000-0000-0000-0000-000000000003',
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      nom: 'SAS Transport Rapide Express',
      siren: '914582103',
      email_contact: 'contact@trans-express.fr',
      telephone: '+33 1 45 67 89 10',
      statut: StatutAcces.SUSPENDU,
      created_at: new Date(Date.now() - 60 * 86400000).toISOString(),
      updated_at: new Date(Date.now() - 60 * 86400000).toISOString()
    },
    {
      id: 'cli-00000000-0000-0000-0000-000000000004',
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      nom: 'EURL Fleuriste Des Lys',
      siren: '789456123',
      email_contact: 'claire@fleuristedeslys.fr',
      telephone: '+33 4 78 90 12 34',
      statut: StatutAcces.ACTIF,
      created_at: new Date(Date.now() - 5 * 86400000).toISOString(),
      updated_at: new Date(Date.now() - 5 * 86400000).toISOString()
    }
  ];

  getClients(params?: { statut?: StatutAcces; comptable_id?: string }): Observable<Client[]> {
    return this.api.get<Client[]>('/api/clients', params).pipe(
      catchError(() => {
        let list = this.demoClients;
        if (params?.statut) {
          list = list.filter(c => c.statut === params.statut);
        }
        return of(list);
      })
    );
  }

  getClientById(id: string): Observable<Client> {
    return this.api.get<Client>(`/api/clients/${id}`).pipe(
      catchError(() => {
        const found = this.demoClients.find(c => c.id === id) || this.demoClients[0];
        return of(found);
      })
    );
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
