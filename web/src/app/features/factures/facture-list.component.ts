import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterModule } from '@angular/router';
import { FactureFilters, FacturesService } from './factures.service';
import { ClientsService } from '../clients/clients.service';
import { FactureListItem, StatutFacture } from '../../core/models/facture.model';
import { Client } from '../../core/models/client.model';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge.component';
import { RiskBadgeComponent } from '../../shared/components/risk-badge/risk-badge.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { MontantPipe } from '../../shared/pipes/montant.pipe';

@Component({
  selector: 'app-facture-list',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, StatusBadgeComponent, RiskBadgeComponent, EmptyStateComponent, MontantPipe],
  template: `
    <div class="factures-page">
      <!-- Page Header -->
      <div class="page-header">
        <div>
          <h2 class="page-title">Factures</h2>
          <p class="page-sub">Centralisation des factures téléversées par vos clients et contrôle des écritures</p>
        </div>
        <div class="header-actions">
          <button class="btn btn-secondary" (click)="exportCSV()">
            <span class="material-icons-outlined">download</span>
            <span>Exporter en CSV</span>
          </button>
          <button class="btn btn-primary" (click)="exportCSV('journal')" title="Factures validées, écritures au plan comptable marocain">
            <span class="material-icons-outlined">menu_book</span>
            <span>Journal des achats</span>
          </button>
        </div>
      </div>

      <!-- Filters Toolbar -->
      <div class="filter-panel">
        <div class="filter-group">
          <label class="filter-label">Dossier Client</label>
          <select [(ngModel)]="selectedClientId" (change)="applyFilters()" class="select-control">
            <option value="">Tous les clients</option>
            <option *ngFor="let c of clients" [value]="c.id">{{ c.nom }}</option>
          </select>
        </div>

        <div class="filter-group">
          <label class="filter-label">Statut de la pièce</label>
          <select [(ngModel)]="selectedStatut" (change)="applyFilters()" class="select-control">
            <option value="">Tous les statuts</option>
            <option [value]="StatutFacture.A_VALIDER">À valider</option>
            <option [value]="StatutFacture.VALIDEE">Validée</option>
            <option [value]="StatutFacture.RECUE">Reçue</option>
            <option [value]="StatutFacture.OCR_EN_COURS">OCR en cours</option>
            <option [value]="StatutFacture.REJETEE">Rejetée</option>
            <option [value]="StatutFacture.ECHEC_EXTRACTION">Échec d'extraction</option>
          </select>
        </div>

        <div class="filter-group">
          <label class="filter-label">Date début</label>
          <input type="date" [(ngModel)]="dateDebut" (change)="applyFilters()" class="date-control" />
        </div>

        <div class="filter-group">
          <label class="filter-label">Date fin</label>
          <input type="date" [(ngModel)]="dateFin" (change)="applyFilters()" class="date-control" />
        </div>

        <div class="filter-group">
          <label class="filter-label" for="tri-factures">Trier par</label>
          <select id="tri-factures" [(ngModel)]="tri" (change)="applyFilters()" class="select-control">
            <option value="risque">Risque (plus risquées d'abord)</option>
            <option value="recent">Date de réception</option>
          </select>
        </div>

        <div class="filter-group filter-actions">
          <button class="btn btn-sm btn-secondary" (click)="resetFilters()">
            <span class="material-icons-outlined">refresh</span>
            <span>Réinitialiser</span>
          </button>
        </div>
      </div>

      <!-- Main Table / States -->
      <div class="card">
        <div *ngIf="isLoading" class="loading-state">
          <div class="spinner"></div>
          <span>Chargement des justificatifs...</span>
        </div>

        <div *ngIf="!isLoading && factures.length === 0">
          <app-empty-state
            icon="receipt_long"
            title="Aucune facture trouvée"
            description="Aucun justificatif ne correspond à vos critères de recherche.">
          </app-empty-state>
        </div>

        <div *ngIf="!isLoading && factures.length > 0" class="table-responsive">
          <table class="table">
            <thead>
              <tr>
                <th>Fichier / Reçu le</th>
                <th>Dossier client</th>
                <th>Fournisseur extrait</th>
                <th>N° Facture</th>
                <th>Montant TTC</th>
                <th>Risque</th>
                <th>Statut</th>
                <th style="text-align: right;">Action</th>
              </tr>
            </thead>
            <tbody>
              <tr *ngFor="let f of factures">
                <td>
                  <div class="file-info">
                    <span class="material-icons-outlined file-icon">description</span>
                    <div>
                      <div class="file-name">{{ f.filename }}</div>
                      <div class="file-date">{{ f.created_at | date:'dd/MM/yyyy HH:mm' }}</div>
                    </div>
                  </div>
                </td>
                <td>
                  <span class="client-badge">{{ getClientName(f.client_id) }}</span>
                </td>
                <td class="font-medium">
                  {{ f.fournisseur || '-' }}
                </td>
                <td>
                  {{ f.numero_facture || '-' }}
                </td>
                <td class="font-bold">
                  {{ f.montant_ttc | montant:f.devise }}
                </td>
                <td>
                  <app-risk-badge [niveau]="f.risque_niveau" [score]="f.risque_score" [motifs]="f.risque_motifs || []"></app-risk-badge>
                  <div class="risk-reason" *ngIf="f.risque_motifs?.length">{{ f.risque_motifs![0] }}</div>
                </td>
                <td>
                  <app-status-badge [status]="f.statut"></app-status-badge>
                </td>
                <td style="text-align: right;">
                  <a [routerLink]="['/factures', f.id, 'validation']" class="btn btn-sm btn-primary">
                    <span class="material-icons-outlined">verified</span>
                    <span>Vérifier</span>
                  </a>
                </td>
              </tr>
            </tbody>
          </table>
          <div class="pagination" *ngIf="total > pageSize">
            <span>{{ offset + 1 }}–{{ offset + factures.length }} sur {{ total }}</span>
            <button class="btn btn-sm btn-secondary" (click)="goToPage(-1)" [disabled]="offset === 0">Précédent</button>
            <button class="btn btn-sm btn-secondary" (click)="goToPage(1)" [disabled]="offset + pageSize >= total">Suivant</button>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .pagination {
      display: flex;
      justify-content: flex-end;
      align-items: center;
      gap: 8px;
      padding: 12px 16px;
      font-size: 0.85rem;
      color: var(--color-text-secondary, inherit);
    }
    .factures-page {
      display: flex;
      flex-direction: column;
      gap: 20px;
    }
    .page-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .page-title {
      font-size: 1.45rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0 0 4px 0;
    }
    .page-sub {
      font-size: 0.88rem;
      color: var(--color-text-muted);
      margin: 0;
    }
    .filter-panel {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      padding: 16px 20px;
      display: flex;
      align-items: flex-end;
      gap: 16px;
      flex-wrap: wrap;
    }
    .filter-group {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .filter-label {
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--color-text-muted);
    }
    .select-control, .date-control {
      height: 38px;
      padding: 0 10px;
      border: 1px solid var(--color-border-strong);
      border-radius: 6px;
      font-size: 0.88rem;
      background: var(--color-surface);
    }
    .filter-actions {
      margin-left: auto;
    }
    .header-actions {
      display: flex;
      gap: var(--space-2);
      flex-wrap: wrap;
    }
    @media (max-width: 767px) {
      .page-header {
        flex-direction: column;
        align-items: stretch;
        gap: var(--space-3);
      }
      .header-actions .btn {
        flex: 1 1 0;
      }
      .filter-panel {
        display: grid;
        grid-template-columns: 1fr 1fr;
        align-items: end;
        padding: var(--space-4);
      }
      .filter-group:first-child,
      .filter-group:nth-child(2) {
        grid-column: 1 / -1;
      }
      .select-control, .date-control {
        width: 100%;
        min-width: 0;
        height: 44px;
        font-size: 1rem;
      }
      .filter-actions {
        grid-column: 1 / -1;
        margin-left: 0;
      }
      .filter-actions .btn {
        width: 100%;
      }
    }
    .card {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      overflow: hidden;
      box-shadow: var(--shadow-sm);
    }
    .table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
    }
    .table th {
      background-color: var(--color-surface-muted);
      padding: 12px 18px;
      font-weight: 600;
      color: var(--color-text-muted);
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      border-bottom: 1px solid var(--color-border);
      text-align: left;
    }
    .table td {
      padding: 16px 18px;
      border-bottom: 1px solid var(--color-border);
      color: var(--color-text);
    }
    .file-info {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .file-icon {
      color: var(--color-primary);
      font-size: 24px;
    }
    .file-name {
      font-weight: 600;
      color: var(--color-text);
    }
    .file-date {
      font-size: 0.75rem;
      color: var(--color-text-muted);
    }
    .client-badge {
      background: var(--color-surface-muted);
      padding: 3px 8px;
      border-radius: 4px;
      font-size: 0.8rem;
      font-weight: 500;
      color: var(--color-text);
    }
    .font-bold {
      font-weight: 700;
    }
    .risk-reason {
      margin-top: 4px;
      max-width: 220px;
      font-size: 0.75rem;
      color: var(--color-text-muted);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .font-medium {
      font-weight: 500;
    }
    .loading-state {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 60px;
      color: var(--color-text-muted);
    }
    .spinner {
      width: 24px;
      height: 24px;
      border: 2px solid var(--color-border-strong);
      border-top-color: var(--color-primary);
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }
  `]
})
export class FactureListComponent implements OnInit {
  private facturesService = inject(FacturesService);
  private clientsService = inject(ClientsService);
  private route = inject(ActivatedRoute);

  public StatutFacture = StatutFacture;
  public factures: FactureListItem[] = [];
  public readonly pageSize = 50;
  public offset = 0;
  public total = 0;
  public clients: Client[] = [];
  public clientsMap: Map<string, string> = new Map();
  public isLoading = true;

  public selectedClientId = '';
  public selectedStatut = '';
  public dateDebut = '';
  public dateFin = '';
  /** Par défaut, la file est triée par risque : le comptable vérifie d'abord les pièces douteuses */
  public tri: 'risque' | 'recent' = 'risque';

  ngOnInit(): void {
    if (this.route.snapshot.queryParams['tri'] === 'recent') {
      this.tri = 'recent';
    }
    const qClientId = this.route.snapshot.queryParams['client_id'];
    if (qClientId) {
      this.selectedClientId = qClientId;
    }
    // Lien direct depuis le tableau de bord : /factures?statut=A_VALIDER
    const qStatut = this.route.snapshot.queryParams['statut'];
    if (qStatut && (Object.values(StatutFacture) as string[]).includes(qStatut)) {
      this.selectedStatut = qStatut;
    }

    this.clientsService.getClients().subscribe({
      next: clients => {
        this.clients = clients;
        clients.forEach(c => this.clientsMap.set(c.id, c.nom));
        this.loadFactures();
      },
      // La liste des factures reste utilisable même si l'annuaire clients échoue
      error: () => this.loadFactures()
    });
  }

  getClientName(clientId: string): string {
    return this.clientsMap.get(clientId) || 'Client ' + clientId.substring(0, 6);
  }

  loadFactures(): void {
    this.isLoading = true;

    const params: FactureFilters = {
      client_id: this.selectedClientId || undefined,
      statut: (this.selectedStatut as StatutFacture) || undefined,
      start_date: this.dateDebut || undefined,
      end_date: this.dateFin || undefined,
      limit: this.pageSize,
      offset: this.offset,
      tri: this.tri
    };

    this.facturesService.getFacturesPage(params).subscribe({
      next: ({ items, total }) => {
        this.factures = items;
        this.total = total;
        this.isLoading = false;
      },
      error: () => {
        this.isLoading = false;
      }
    });
  }

  /** Un filtre modifié repart de la première page */
  applyFilters(): void {
    this.offset = 0;
    this.loadFactures();
  }

  goToPage(direction: 1 | -1): void {
    this.offset = Math.max(0, this.offset + direction * this.pageSize);
    this.loadFactures();
  }

  resetFilters(): void {
    this.offset = 0;
    this.selectedClientId = '';
    this.selectedStatut = '';
    this.dateDebut = '';
    this.dateFin = '';
    this.loadFactures();
  }

  exportCSV(format: 'csv' | 'journal' = 'csv'): void {
    this.facturesService.downloadExport(format, this.selectedClientId || undefined).subscribe({
      next: blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `comptascan_${format === 'journal' ? 'journal_achats' : 'export'}_${new Date().toISOString().slice(0, 10)}.csv`;
        a.click();
        setTimeout(() => window.URL.revokeObjectURL(url), 0);
      },
      error: () => alert("L'export a échoué. Réessayez dans un instant.")
    });
  }
}

