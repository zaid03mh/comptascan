import { Injectable, inject } from '@angular/core';
import { Observable, catchError, of } from 'rxjs';
import { ApiService } from '../../core/services/api.service';
import {
  Facture,
  FactureCorrectionPayload,
  FactureListItem,
  FactureValiderPayload,
  StatutFacture
} from '../../core/models/facture.model';

export interface FactureFilters {
  client_id?: string;
  statut?: StatutFacture;
  start_date?: string;
  end_date?: string;
  search?: string;
}

@Injectable({
  providedIn: 'root'
})
export class FacturesService {
  private api = inject(ApiService);

  private demoFactures: Facture[] = [
    {
      id: 'fac-00000000-0000-0000-0000-000000000001',
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      client_id: 'cli-00000000-0000-0000-0000-000000000001',
      filename: 'facture_totalenergies_novembre.jpg',
      storage_path: 'cab/cli/2026/11/fac-01.jpg',
      mime_type: 'image/jpeg',
      statut: StatutFacture.A_VALIDER,
      fournisseur: 'TotalEnergies Pro',
      numero_facture: 'FA-2026-9941',
      date_facture: '2026-11-12',
      date_echeance: '2026-12-12',
      montant_ht: 118.75,
      montant_tva: 23.75,
      montant_ttc: 142.50,
      devise: 'EUR',
      created_at: new Date(Date.now() - 3600000).toISOString(),
      updated_at: new Date(Date.now() - 3600000).toISOString(),
      extractions: [],
      lignes: [
        {
          description: 'Carburant Diesel B7 - Véhicule livraison',
          quantite: 75.0,
          prix_unitaire_ht: 1.583,
          taux_tva: 20.0,
          montant_ttc: 142.50
        }
      ]
    },
    {
      id: 'fac-00000000-0000-0000-0000-000000000002',
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      client_id: 'cli-00000000-0000-0000-0000-000000000001',
      filename: 'metro_farine_beurre.pdf',
      storage_path: 'cab/cli/2026/11/fac-02.jpg',
      mime_type: 'application/pdf',
      statut: StatutFacture.VALIDEE,
      fournisseur: 'Métro Cash & Carry',
      numero_facture: 'FAC-2026-0042',
      date_facture: '2026-11-10',
      date_echeance: '2026-11-25',
      montant_ht: 1132.55,
      montant_tva: 113.25,
      montant_ttc: 1245.80,
      devise: 'EUR',
      created_at: new Date(Date.now() - 86400000).toISOString(),
      updated_at: new Date(Date.now() - 86400000).toISOString(),
      extractions: [],
      lignes: [
        {
          description: 'Farine T55 biologique 25kg (x10)',
          quantite: 10.0,
          prix_unitaire_ht: 45.0,
          taux_tva: 5.5,
          montant_ttc: 474.75
        },
        {
          description: 'Beurre doux AOP Charentes-Poitou 5kg (x5)',
          quantite: 5.0,
          prix_unitaire_ht: 136.51,
          taux_tva: 5.5,
          montant_ttc: 771.05
        }
      ]
    },
    {
      id: 'fac-00000000-0000-0000-0000-000000000003',
      cabinet_id: 'cab-00000000-0000-0000-0000-000000000001',
      client_id: 'cli-00000000-0000-0000-0000-000000000002',
      filename: 'orange_fibre_pro.png',
      storage_path: 'cab/cli/2026/11/fac-03.jpg',
      mime_type: 'image/png',
      statut: StatutFacture.A_VALIDER,
      fournisseur: 'Orange Business',
      numero_facture: 'INV-88419',
      date_facture: '2026-11-08',
      date_echeance: '2026-11-30',
      montant_ht: 74.92,
      montant_tva: 14.98,
      montant_ttc: 89.90,
      devise: 'EUR',
      created_at: new Date(Date.now() - 172800000).toISOString(),
      updated_at: new Date(Date.now() - 172800000).toISOString(),
      extractions: [],
      lignes: [
        {
          description: 'Abonnement Livebox Fibre Pro',
          quantite: 1.0,
          prix_unitaire_ht: 74.92,
          taux_tva: 20.0,
          montant_ttc: 89.90
        }
      ]
    }
  ];

  getFactures(params?: FactureFilters): Observable<any[]> {
    return this.api.get<any[]>('/api/factures', params).pipe(
      catchError(() => {
        let list = this.demoFactures;
        if (params?.statut) {
          list = list.filter(f => f.statut === params.statut);
        }
        if (params?.client_id) {
          list = list.filter(f => f.client_id === params.client_id);
        }
        return of(list);
      })
    );
  }

  getFactureById(id: string): Observable<Facture> {
    return this.api.get<Facture>(`/api/factures/${id}`).pipe(
      catchError(() => {
        const found = this.demoFactures.find(f => f.id === id) || this.demoFactures[0];
        return of(found);
      })
    );
  }

  corrigerFacture(id: string, payload: FactureCorrectionPayload): Observable<Facture> {
    return this.api.put<Facture>(`/api/factures/${id}`, payload);
  }

  validerFacture(id: string, payload: FactureValiderPayload): Observable<Facture> {
    return this.api.post<Facture>(`/api/factures/${id}/valider`, payload);
  }

  /** Relance l'OCR et l'extraction d'une facture en échec de traitement. */
  relancerFacture(id: string): Observable<Facture> {
    return this.api.post<Facture>(`/api/factures/${id}/relancer`, {});
  }

  uploadFacture(file: File, clientId: string): Observable<Facture> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('client_id', clientId);
    return this.api.postFormData<Facture>('/api/factures/upload', formData);
  }

  /**
   * L'image est protégée par le JWT : on la télécharge via HttpClient (l'intercepteur
   * ajoute le header Authorization) puis on l'affiche avec une URL blob locale.
   */
  getFactureImage(id: string): Observable<Blob> {
    return this.api.getBlob(`/api/factures/${id}/raw`);
  }

  downloadExport(format: 'csv' | 'json' = 'csv', clientId?: string): Observable<Blob> {
    return this.api.getBlob('/api/factures/export/download', { format, client_id: clientId });
  }
}
