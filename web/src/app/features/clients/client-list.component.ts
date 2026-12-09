import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { ClientsService } from './clients.service';
import { Client, StatutAcces } from '../../core/models/client.model';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { ClientFormComponent } from './client-form.component';
import { ConfirmDialogComponent } from '../../shared/components/confirm-dialog/confirm-dialog.component';

@Component({
  selector: 'app-client-list',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, MatDialogModule, StatusBadgeComponent, EmptyStateComponent],
  template: `
    <div class="page-container-inner">
      <!-- Page Header -->
      <div class="page-header">
        <div>
          <h2 class="page-title">Clients</h2>
          <p class="page-sub">Gérez l'ensemble des dossiers clients, leurs coordonnées et leurs accès mobile</p>
        </div>
        <button class="btn btn-primary" (click)="openAddClientModal()">
          <span class="material-icons-outlined">add</span>
          <span>Nouveau client</span>
        </button>
      </div>

      <!-- Filters & Search Toolbar -->
      <div class="toolbar-card">
        <div class="search-box">
          <span class="material-icons-outlined">search</span>
          <input
            type="text"
            [(ngModel)]="searchQuery"
            (ngModelChange)="applyFilter()"
            placeholder="Rechercher par société, SIREN ou email..."
          />
        </div>

        <div class="status-filters">
          <button
            class="filter-chip"
            [class.active]="selectedStatus === 'TOUS'"
            (click)="setStatusFilter('TOUS')">
            Tous ({{ clients.length }})
          </button>
          <button
            class="filter-chip"
            [class.active]="selectedStatus === StatutAcces.ACTIF"
            (click)="setStatusFilter(StatutAcces.ACTIF)">
            Actifs
          </button>
          <button
            class="filter-chip"
            [class.active]="selectedStatus === StatutAcces.SUSPENDU"
            (click)="setStatusFilter(StatutAcces.SUSPENDU)">
            Suspendus
          </button>
        </div>
      </div>

      <!-- Data Table or States -->
      <div class="card">
        <div *ngIf="isLoading" class="loading-box">
          <div class="spinner"></div>
          <span>Chargement du portefeuille...</span>
        </div>

        <div *ngIf="!isLoading && filteredClients.length === 0">
          <app-empty-state
            icon="people_outline"
            title="Aucun client trouvé"
            description="Aucun dossier client ne correspond aux filtres appliqués ou votre cabinet n'a pas encore ajouté de client.">
            <button class="btn btn-primary" (click)="openAddClientModal()">
              Ajouter le premier client
            </button>
          </app-empty-state>
        </div>

        <div *ngIf="!isLoading && filteredClients.length > 0" class="table-responsive">
          <table class="table">
            <thead>
              <tr>
                <th>Entreprise & SIREN</th>
                <th>Contact</th>
                <th>Date de création</th>
                <th>Statut d'accès</th>
                <th style="text-align: right;">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr *ngFor="let client of filteredClients">
                <td>
                  <div class="client-name">{{ client.nom }}</div>
                  <div class="client-siren">SIREN : {{ client.siren || 'Non renseigné' }}</div>
                </td>
                <td>
                  <div class="client-email">{{ client.email_contact }}</div>
                  <div class="client-phone">{{ client.telephone || '-' }}</div>
                </td>
                <td>{{ client.created_at | date:'dd/MM/yyyy' }}</td>
                <td>
                  <app-status-badge [status]="client.statut"></app-status-badge>
                </td>
                <td style="text-align: right;">
                  <div class="actions-group">
                    <a
                      [routerLink]="['/factures']"
                      [queryParams]="{ client_id: client.id }"
                      class="btn btn-sm btn-secondary"
                      title="Consulter les factures">
                      <span class="material-icons-outlined">receipt_long</span>
                      <span>Pièces</span>
                    </a>

                    <button
                      *ngIf="client.statut === StatutAcces.ACTIF"
                      class="btn btn-sm btn-warning"
                      (click)="toggleSuspendClient(client)"
                      title="Suspendre l'accès">
                      <span class="material-icons-outlined">pause_circle</span>
                    </button>

                    <button
                      *ngIf="client.statut === StatutAcces.SUSPENDU"
                      class="btn btn-sm btn-success"
                      (click)="toggleSuspendClient(client)"
                      title="Réactiver l'accès">
                      <span class="material-icons-outlined">play_circle</span>
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .page-container-inner {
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
    .toolbar-card {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      padding: 16px 20px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      flex-wrap: wrap;
    }
    .search-box {
      display: flex;
      align-items: center;
      gap: 10px;
      background: var(--color-surface-muted);
      border: 1px solid var(--color-border-strong);
      border-radius: 8px;
      padding: 0 14px;
      height: 42px;
      width: 380px;
    }
    .search-box input {
      border: none;
      background: transparent;
      outline: none;
      font-size: 0.9rem;
      width: 100%;
      color: var(--color-text);
    }
    .search-box span {
      color: var(--color-text-muted);
    }
    .status-filters {
      display: flex;
      gap: 8px;
    }
    .filter-chip {
      padding: 6px 14px;
      border-radius: 9999px;
      font-size: 0.82rem;
      font-weight: 500;
      border: 1px solid var(--color-border);
      background: var(--color-surface);
      color: var(--color-text-muted);
      cursor: pointer;
      transition: all 0.15s;
    }
    .filter-chip.active {
      background: var(--color-primary);
      border-color: var(--color-primary);
      color: var(--color-on-primary);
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
      font-size: 0.9rem;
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
    .client-name {
      font-weight: 600;
      color: var(--color-text);
    }
    .client-siren {
      font-size: 0.78rem;
      color: var(--color-text-muted);
    }
    .client-email {
      font-weight: 500;
    }
    .client-phone {
      font-size: 0.78rem;
      color: var(--color-text-muted);
    }
    .actions-group {
      display: inline-flex;
      gap: 8px;
      align-items: center;
    }
    .btn-warning {
      background: var(--color-warning-soft);
      color: var(--color-warning-text);
      border: 1px solid var(--color-warning-border);
    }
    .btn-warning:hover {
      background: var(--color-warning-soft);
    }
    .btn-success {
      background: var(--color-success-soft);
      color: var(--color-success-text);
      border: 1px solid var(--color-success-border);
    }
    .btn-success:hover {
      background: var(--color-success-soft);
    }
    .loading-box {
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
export class ClientListComponent implements OnInit {
  private clientsService = inject(ClientsService);
  private dialog = inject(MatDialog);

  public StatutAcces = StatutAcces;
  public clients: Client[] = [];
  public filteredClients: Client[] = [];
  public isLoading = true;

  public searchQuery = '';
  public selectedStatus: string = 'TOUS';

  ngOnInit(): void {
    this.loadClients();
  }

  loadClients(): void {
    this.isLoading = true;
    this.clientsService.getClients().subscribe({
      next: (data) => {
        this.clients = data;
        this.applyFilter();
        this.isLoading = false;
      },
      error: () => {
        this.isLoading = false;
      }
    });
  }

  setStatusFilter(status: string): void {
    this.selectedStatus = status;
    this.applyFilter();
  }

  applyFilter(): void {
    let result = this.clients;

    if (this.selectedStatus !== 'TOUS') {
      result = result.filter(c => c.statut === this.selectedStatus);
    }

    if (this.searchQuery.trim()) {
      const q = this.searchQuery.toLowerCase();
      result = result.filter(c =>
        c.nom.toLowerCase().includes(q) ||
        (c.siren && c.siren.includes(q)) ||
        c.email_contact.toLowerCase().includes(q)
      );
    }

    this.filteredClients = result;
  }

  openAddClientModal(): void {
    const dialogRef = this.dialog.open(ClientFormComponent, {
      width: '500px'
    });

    dialogRef.afterClosed().subscribe((created: unknown) => {
      if (created) {
        this.loadClients();
      }
    });
  }

  toggleSuspendClient(client: Client): void {
    const isActif = client.statut === StatutAcces.ACTIF;
    const newStatus = isActif ? StatutAcces.SUSPENDU : StatutAcces.ACTIF;

    const dialogRef = this.dialog.open(ConfirmDialogComponent, {
      data: {
        title: isActif ? `Suspendre le client ${client.nom}` : `Réactiver le client ${client.nom}`,
        message: isActif 
          ? 'En suspendant ce client, l\'utilisateur ne pourra plus téléverser de nouvelles factures depuis l\'application mobile.'
          : 'En réactivant ce client, son accès mobile sera rétabli immédiatement.',
        confirmText: isActif ? 'Suspendre' : 'Réactiver',
        isDestructive: isActif
      }
    });

    dialogRef.afterClosed().subscribe(confirmed => {
      if (confirmed) {
        this.clientsService.updateStatut(client.id, newStatus).subscribe((updated) => {
          Object.assign(client, updated);
          this.applyFilter();
        });
      }
    });
  }
}

