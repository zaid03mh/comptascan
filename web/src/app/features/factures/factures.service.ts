import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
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
  limit?: number;
  offset?: number;
  /** 'recent' (défaut côté API) ou 'risque' : les pièces les plus risquées d'abord */
  tri?: 'recent' | 'risque';
}

/** Compteurs calculés côté serveur (indépendants de la pagination) */
export interface FactureStats {
  par_statut: Partial<Record<StatutFacture, number>>;
  total_ttc_valide: number;
  recues_aujourdhui: number;
}

@Injectable({
  providedIn: 'root'
})
export class FacturesService {
  private api = inject(ApiService);

  getFactures(params?: FactureFilters): Observable<any[]> {
    return this.api.get<any[]>('/api/factures', params);
  }

  getFacturesPage(params: FactureFilters): Observable<{ items: any[]; total: number }> {
    return this.api.getPage<any>('/api/factures', params);
  }

  getStats(): Observable<FactureStats> {
    return this.api.get<FactureStats>('/api/factures/stats');
  }

  getFactureById(id: string): Observable<Facture> {
    return this.api.get<Facture>(`/api/factures/${id}`);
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

  downloadExport(format: 'csv' | 'json' | 'journal' = 'csv', clientId?: string): Observable<Blob> {
    return this.api.getBlob('/api/factures/export/download', { format, client_id: clientId });
  }
}
