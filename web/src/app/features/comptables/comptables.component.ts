import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { ApiService } from '../../core/services/api.service';
import { Comptable } from '../../core/models/cabinet.model';
import { Role } from '../../core/models/user.model';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { ComptableFormComponent } from './comptable-form.component';

@Component({
  selector: 'app-comptables',
  standalone: true,
  imports: [CommonModule, MatDialogModule, EmptyStateComponent],
  template: `
    <div class="comptables-page">
      <div class="page-header">
        <div>
          <h2 class="page-title">Comptables</h2>
          <p class="page-sub">Gérez les collaborateurs, leurs missions et leurs permissions d'accès</p>
        </div>
        <button class="btn btn-primary" (click)="openInviteModal()">
          <span class="material-icons-outlined">person_add</span>
          <span>Nouveau comptable</span>
        </button>
      </div>

      <div class="card table-card">
        <div class="card-header">
          <h3 class="card-title">Membres du cabinet ({{ comptables.length }})</h3>
        </div>

        <div *ngIf="isLoading" class="loading-state">
          <div class="spinner"></div>
          <span>Chargement des collaborateurs...</span>
        </div>

        <div *ngIf="!isLoading && comptables.length === 0">
          <app-empty-state
            icon="badge"
            title="Aucun collaborateur"
            description="Ajoutez les membres de votre cabinet pour gérer leurs permissions d'accès.">
            <button class="btn btn-primary" (click)="openInviteModal()">
              Ajouter le premier comptable
            </button>
          </app-empty-state>
        </div>

        <div *ngIf="!isLoading && comptables.length > 0" class="table-responsive">
          <table class="table">
            <thead>
              <tr>
                <th>Collaborateur</th>
                <th>Email</th>
                <th>Rôle interne</th>
                <th>Date d'arrivée</th>
              </tr>
            </thead>
            <tbody>
              <tr *ngFor="let c of comptables">
                <td>
                  <div class="name-box">
                    <div class="avatar">{{ c.prenom.charAt(0) }}{{ c.nom.charAt(0) }}</div>
                    <span class="full-name">{{ c.prenom }} {{ c.nom }}</span>
                  </div>
                </td>
                <td>{{ c.email }}</td>
                <td>
                  <span class="role-badge" [ngClass]="c.role === Role.ADMIN_CABINET ? 'associe' : 'collaborateur'">
                    {{ formatRole(c.role) }}
                  </span>
                </td>
                <td>{{ c.created_at | date:'dd/MM/yyyy' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .comptables-page {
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
    .card {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      overflow: hidden;
      box-shadow: var(--shadow-sm);
    }
    .card-header {
      padding: 18px 24px;
      border-bottom: 1px solid var(--color-border);
    }
    .card-title {
      font-size: 1.1rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0;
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
    .name-box {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .avatar {
      width: 32px;
      height: 32px;
      border-radius: 50%;
      background: var(--color-primary-soft);
      color: var(--color-primary);
      font-size: 0.8rem;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .full-name {
      font-weight: 600;
      color: var(--color-text);
    }
    .role-badge {
      display: inline-block;
      padding: 3px 10px;
      border-radius: 9999px;
      font-size: 0.75rem;
      font-weight: 600;
    }
    .role-badge.collaborateur {
      background-color: var(--color-surface-muted);
      color: var(--color-text-muted);
    }
    .role-badge.associe {
      background-color: var(--color-primary-soft);
      color: var(--color-primary);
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
export class ComptablesComponent implements OnInit {
  private api = inject(ApiService);
  private dialog = inject(MatDialog);

  public Role = Role;
  public comptables: Comptable[] = [];
  public isLoading = true;

  ngOnInit(): void {
    this.loadComptables();
  }

  loadComptables(): void {
    this.isLoading = true;
    this.api.get<Comptable[]>('/api/comptables').subscribe({
      next: (data) => {
        this.comptables = data;
        this.isLoading = false;
      },
      error: () => {
        this.comptables = [
          {
            id: 'c-01',
            cabinet_id: 'cab-01',
            user_id: 'usr-01',
            nom: 'Dupont',
            prenom: 'Jean',
            email: 'j.dupont@cabinet.fr',
            role: Role.ADMIN_CABINET,
            actif: true,
            created_at: new Date(Date.now() - 365 * 86400000).toISOString(),
            updated_at: new Date(Date.now() - 365 * 86400000).toISOString()
          },
          {
            id: 'c-02',
            cabinet_id: 'cab-01',
            user_id: 'usr-02',
            nom: 'Martin',
            prenom: 'Sophie',
            email: 's.martin@cabinet.fr',
            role: Role.COMPTABLE,
            actif: true,
            created_at: new Date(Date.now() - 180 * 86400000).toISOString(),
            updated_at: new Date(Date.now() - 180 * 86400000).toISOString()
          },
          {
            id: 'c-03',
            cabinet_id: 'cab-01',
            user_id: 'usr-03',
            nom: 'Bernard',
            prenom: 'Thomas',
            email: 't.bernard@cabinet.fr',
            role: Role.COMPTABLE,
            actif: true,
            created_at: new Date(Date.now() - 45 * 86400000).toISOString(),
            updated_at: new Date(Date.now() - 45 * 86400000).toISOString()
          }
        ];
        this.isLoading = false;
      }
    });
  }

  formatRole(role: Role): string {
    switch (role) {
      case Role.ADMIN_CABINET: return 'Administrateur';
      case Role.COMPTABLE: return 'Collaborateur';
      default: return role;
    }
  }

  openInviteModal(): void {
    const dialogRef = this.dialog.open(ComptableFormComponent, {
      width: '500px'
    });

    dialogRef.afterClosed().subscribe((created: unknown) => {
      if (created) {
        this.loadComptables();
      }
    });
  }
}
