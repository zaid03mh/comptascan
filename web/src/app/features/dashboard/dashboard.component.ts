import { Component, OnInit, OnDestroy, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import { FacturesService } from '../factures/factures.service';
import { ClientsService } from '../clients/clients.service';
import { WebSocketService } from '../../core/services/websocket.service';
import { AuthService } from '../../core/auth/auth.service';
import { FactureListItem, StatutFacture } from '../../core/models/facture.model';
import { Client, StatutAcces } from '../../core/models/client.model';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { MontantPipe } from '../../shared/pipes/montant.pipe';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule, StatusBadgeComponent, EmptyStateComponent, MontantPipe],
  template: `
    <div class="dashboard-page">
      <!-- Greeting Header -->
      <div class="welcome-header">
        <div>
          <h2 class="welcome-title">Bienvenue, {{ getUserName() }}</h2>
          <p class="welcome-sub">Supervision du flux de pièces comptables en temps réel</p>
        </div>
        <div class="header-actions">
          <a routerLink="/factures" class="btn btn-primary">
            <span class="material-icons-outlined">receipt_long</span>
            <span>Consulter les pièces</span>
          </a>
        </div>
      </div>

      <!-- KPI Cards Grid -->
      <div class="kpi-grid">
        <div class="kpi-card highlight">
          <div class="kpi-icon-box orange">
            <span class="material-icons-outlined">pending_actions</span>
          </div>
          <div class="kpi-info">
            <span class="kpi-label">Pièces à valider</span>
            <div class="kpi-value-row">
              <span class="kpi-value">{{ countAValider }}</span>
              <span class="badge badge-warning" *ngIf="countAValider > 0">À traiter</span>
            </div>
            <span class="kpi-desc">En attente de vérification humaine</span>
          </div>
        </div>

        <div class="kpi-card">
          <div class="kpi-icon-box blue">
            <span class="material-icons-outlined">payments</span>
          </div>
          <div class="kpi-info">
            <span class="kpi-label">Volume TTC validé</span>
            <span class="kpi-value kpi-amount">{{ totalTTC | montant:totalDevise }}</span>
            <span class="kpi-desc">Sur l'ensemble des dossiers clients</span>
          </div>
        </div>

        <div class="kpi-card">
          <div class="kpi-icon-box green">
            <span class="material-icons-outlined">business</span>
          </div>
          <div class="kpi-info">
            <span class="kpi-label">Clients actifs</span>
            <span class="kpi-value">{{ clientsCount }}</span>
            <span class="kpi-desc">Dossiers comptables connectés</span>
          </div>
        </div>

        <div class="kpi-card">
          <div class="kpi-icon-box purple">
            <span class="material-icons-outlined">today</span>
          </div>
          <div class="kpi-info">
            <span class="kpi-label">Reçues aujourd'hui</span>
            <span class="kpi-value">{{ countAujourdhui }}</span>
            <span class="kpi-desc">Nouvelles pièces envoyées par vos clients</span>
          </div>
        </div>
      </div>

      <!-- Two column section: Live feed & pending review -->
      <div class="main-sections">
        <!-- Left: Factures en attente de validation -->
        <div class="section-card">
          <div class="section-header">
            <div>
              <h3 class="section-title">Pièces prioritaires à contrôler</h3>
              <p class="section-sub">Factures extraites par l'IA, en attente de votre contrôle</p>
            </div>
            <a routerLink="/factures" class="text-link">Tout voir &rarr;</a>
          </div>

          <div *ngIf="isLoading" class="loading-state">
            <div class="spinner"></div>
            <span>Chargement des pièces...</span>
          </div>

          <div *ngIf="!isLoading && facturesAValider.length === 0">
            <app-empty-state
              icon="task_alt"
              title="Toutes les pièces sont à jour"
              description="Aucune facture n'est actuellement en attente de validation. Bravo !">
            </app-empty-state>
          </div>

          <div *ngIf="!isLoading && facturesAValider.length > 0" class="table-responsive">
            <table class="table">
              <thead>
                <tr>
                  <th>Client / Société</th>
                  <th>Fournisseur</th>
                  <th>Date</th>
                  <th>Montant TTC</th>
                  <th>N° pièce</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                <tr *ngFor="let f of facturesAValider">
                  <td class="font-medium">{{ getClientName(f.client_id) }}</td>
                  <td>{{ f.fournisseur || 'Non détecté' }}</td>
                  <td>{{ (f.date_facture || f.created_at) | date:'dd/MM/yyyy' }}</td>
                  <td class="font-semibold">{{ f.montant_ttc | montant:f.devise }}</td>
                  <td class="nowrap">{{ f.numero_facture || '-' }}</td>
                  <td>
                    <a [routerLink]="['/factures', f.id, 'validation']" class="btn btn-sm btn-primary">
                      Vérifier
                    </a>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Right: Live Activity Stream -->
        <div class="section-card live-feed-card">
          <div class="section-header">
            <div>
              <h3 class="section-title">Flux d'activité en temps réel</h3>
              <p class="section-sub">Événements instantanés via WebSocket</p>
            </div>
          </div>

          <div class="activity-feed">
            <div *ngIf="liveEvents.length === 0" class="empty-feed">
              <span class="material-icons-outlined text-muted">sensors</span>
              <p>En attente d'événements (nouvelles photos, OCR, extractions)...</p>
            </div>

            <div *ngFor="let ev of liveEvents" class="activity-item">
              <div class="activity-icon" [ngClass]="ev.type">
                <span class="material-icons-outlined">{{ ev.icon }}</span>
              </div>
              <div class="activity-details">
                <span class="activity-text">{{ ev.message }}</span>
                <span class="activity-time">{{ ev.time | date:'HH:mm:ss' }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .dashboard-page {
      display: flex;
      flex-direction: column;
      gap: 28px;
    }
    .welcome-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .welcome-title {
      font-size: 1.5rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0 0 4px 0;
    }
    .welcome-sub {
      font-size: 0.9rem;
      color: var(--color-text-muted);
      margin: 0;
    }
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 20px;
    }
    .kpi-card {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      padding: 22px;
      display: flex;
      gap: 16px;
      box-shadow: var(--shadow-sm);
      transition: transform 0.15s, box-shadow 0.15s;
    }
    .kpi-card:hover {
      box-shadow: var(--shadow-md);
    }
    .kpi-card.highlight {
      border-left: 4px solid var(--color-warning);
    }
    .kpi-icon-box {
      width: 48px;
      height: 48px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }
    .kpi-icon-box.orange {
      background-color: var(--color-warning-soft);
      color: var(--color-warning-text);
    }
    .kpi-icon-box.blue {
      background-color: var(--color-primary-soft);
      color: var(--color-primary);
    }
    .kpi-icon-box.green {
      background-color: var(--color-success-soft);
      color: var(--color-success-text);
    }
    .kpi-icon-box.purple {
      background-color: var(--color-primary-soft);
      color: var(--color-primary);
    }
    .kpi-icon-box span {
      font-size: 26px;
    }
    .kpi-info {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .kpi-label {
      font-size: 0.8rem;
      font-weight: 600;
      color: var(--color-text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    .kpi-value-row {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .kpi-value {
      font-size: 1.5rem;
      line-height: 1.2;
      font-weight: 700;
      color: var(--color-text);
      white-space: nowrap;
    }
    .kpi-value.kpi-amount {
      font-size: 1.25rem;
    }
    .nowrap {
      white-space: nowrap;
    }
    .kpi-desc {
      font-size: 0.75rem;
      color: var(--color-text-muted);
    }
    .main-sections {
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 24px;
    }
    @media (max-width: 1024px) {
      .main-sections {
        grid-template-columns: 1fr;
      }
    }
    .section-card {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      padding: 24px;
      box-shadow: var(--shadow-sm);
    }
    .section-header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 20px;
    }
    .section-title {
      font-size: 1.15rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0 0 4px 0;
    }
    .section-sub {
      font-size: 0.85rem;
      color: var(--color-text-muted);
      margin: 0;
    }
    .text-link {
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--color-primary);
      text-decoration: none;
    }
    .table-responsive {
      overflow-x: auto;
    }
    .table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
    }
    .table th {
      text-align: left;
      padding: 10px 12px;
      font-weight: 600;
      color: var(--color-text-muted);
      border-bottom: 1px solid var(--color-border);
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .table td {
      padding: 14px 12px;
      border-bottom: 1px solid var(--color-border);
      color: var(--color-text);
    }
    .confidence-pill {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 9999px;
      font-size: 0.75rem;
      font-weight: 600;
    }
    .confidence-pill.high {
      background-color: var(--color-success-soft);
      color: var(--color-success-text);
    }
    .confidence-pill.mid {
      background-color: var(--color-warning-soft);
      color: var(--color-warning-text);
    }
    .activity-feed {
      display: flex;
      flex-direction: column;
      gap: 12px;
      max-height: 400px;
      overflow-y: auto;
    }
    .activity-item {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 10px;
      border-radius: 8px;
      background-color: var(--color-surface-muted);
    }
    .activity-icon {
      width: 34px;
      height: 34px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }
    .activity-icon.upload { background-color: var(--color-primary-soft); color: var(--color-primary); }
    .activity-icon.ocr { background-color: var(--color-neutral-soft); color: var(--color-neutral); }
    .activity-icon.extracted { background-color: var(--color-success-soft); color: var(--color-success-text); }
    .activity-details {
      display: flex;
      flex-direction: column;
      gap: 2px;
      flex: 1;
    }
    .activity-text {
      font-size: 0.85rem;
      font-weight: 500;
      color: var(--color-text);
    }
    .activity-time {
      font-size: 0.72rem;
      color: var(--color-text-muted);
    }
    .empty-feed {
      text-align: center;
      padding: 32px 16px;
      color: var(--color-text-muted);
      font-size: 0.85rem;
    }
    .empty-feed span {
      font-size: 32px;
      margin-bottom: 8px;
    }
    .loading-state {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 40px;
      color: var(--color-text-muted);
    }
    .spinner {
      width: 20px;
      height: 20px;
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
export class DashboardComponent implements OnInit, OnDestroy {
  private facturesService = inject(FacturesService);
  private clientsService = inject(ClientsService);
  private wsService = inject(WebSocketService);
  private authService = inject(AuthService);

  private wsSub?: Subscription;

  public isLoading = true;
  public facturesAValider: FactureListItem[] = [];
  public countAujourdhui = 0;
  public totalDevise = 'MAD';
  public clientsMap: Map<string, string> = new Map();
  public countAValider = 0;
  public totalTTC = 0;
  public clientsCount = 0;

  public liveEvents: Array<{ type: string; icon: string; message: string; time: Date }> = [];

  ngOnInit(): void {
    this.loadData();
    this.listenToWebSocket();
  }

  ngOnDestroy(): void {
    this.wsSub?.unsubscribe();
  }

  getUserName(): string {
    const user = this.authService.currentUserValue;
    return user?.prenom || user?.email?.split('@')[0] || 'Comptable';
  }

  getClientName(clientId: string): string {
    return this.clientsMap.get(clientId) || 'Client ' + clientId.substring(0, 6);
  }

  loadData(): void {
    this.isLoading = true;

    // Load clients first
    this.clientsService.getClients().subscribe({
      next: (clients: Client[]) => {
        this.clientsCount = clients.filter(c => c.statut === StatutAcces.ACTIF).length;
        clients.forEach(c => this.clientsMap.set(c.id, c.nom));

        // Load invoices
        this.facturesService.getFactures().subscribe({
          next: (factures: FactureListItem[]) => {
            this.isLoading = false;
            const aValider = factures.filter(f => f.statut === StatutFacture.A_VALIDER);
            this.facturesAValider = aValider.slice(0, 8);
            this.countAValider = aValider.length;
            const today = new Date().toDateString();
            this.totalDevise = factures.find(f => f.statut === StatutFacture.VALIDEE)?.devise || 'MAD';
            this.countAujourdhui = factures.filter(f => new Date(f.created_at).toDateString() === today).length;

            this.totalTTC = factures.reduce((acc, f) => {
              if (f.statut === StatutFacture.VALIDEE && f.montant_ttc) {
                return acc + f.montant_ttc;
              }
              return acc;
            }, 0);
          },
          error: () => {
            this.isLoading = false;
          }
        });
      },
      error: () => {
        this.isLoading = false;
      }
    });
  }

  private listenToWebSocket(): void {
    this.wsSub = this.wsService.messages$.subscribe(event => {
      let icon = 'info';
      let type = 'upload';
      let message = 'Nouvel événement reçu';

      if (event.event === 'invoice.uploaded') {
        type = 'upload';
        icon = 'cloud_upload';
        message = 'Nouvelle facture téléversée par un client';
      } else if (event.event === 'invoice.ocr_done') {
        type = 'ocr';
        icon = 'document_scanner';
        message = `OCR terminé pour la pièce`;
      } else if (event.event === 'invoice.extracted') {
        type = 'extracted';
        icon = 'check_circle';
        message = `Facture ${event.fournisseur ? event.fournisseur + ' ' : ''}extraite (prête à valider)`;
        this.loadData();
      } else if (event.event === 'client.suspended') {
        type = 'ocr';
        icon = 'pause_circle';
        message = 'Accès client suspendu';
      }

      this.liveEvents.unshift({
        type,
        icon,
        message,
        time: new Date()
      });

      if (this.liveEvents.length > 15) {
        this.liveEvents.pop();
      }
    });
  }
}

