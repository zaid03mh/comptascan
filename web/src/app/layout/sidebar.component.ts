import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { NavigationEnd, Router, RouterModule } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { filter, startWith } from 'rxjs/operators';
import { AuthService } from '../core/auth/auth.service';
import { Role } from '../core/models/user.model';
import { LayoutService } from '../core/services/layout.service';
import { FacturesService } from '../features/factures/factures.service';
import { StatutFacture } from '../core/models/facture.model';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [CommonModule, RouterModule],
  template: `
    <aside class="sidebar" [class.open]="layout.navOpen()" aria-label="Navigation principale">
      <div class="brand">
        <div class="logo-box" aria-hidden="true">
          <span class="material-icons-outlined">document_scanner</span>
        </div>
        <span class="brand-name">ComptaScan</span>
        <button type="button" class="close-btn" (click)="layout.closeNav()" aria-label="Fermer le menu">
          <span class="material-icons-outlined" aria-hidden="true">close</span>
        </button>
      </div>

      <div class="workspace">
        <span class="ws-mark" aria-hidden="true">{{ cabinetInitial() }}</span>
        <span class="ws-text">
          <span class="ws-name" [title]="layout.cabinetNom()">{{ layout.cabinetNom() }}</span>
          <span class="ws-sub">{{ getRoleLabel() }}</span>
        </span>
      </div>

      <nav class="nav">
        <a routerLink="/dashboard" routerLinkActive="active" ariaCurrentWhenActive="page" class="nav-item">
          <span class="material-icons-outlined" aria-hidden="true">space_dashboard</span>
          <span class="nav-label">Tableau de bord</span>
        </a>
        <a routerLink="/factures" routerLinkActive="active" ariaCurrentWhenActive="page" class="nav-item">
          <span class="material-icons-outlined" aria-hidden="true">receipt_long</span>
          <span class="nav-label">Factures</span>
          <span *ngIf="aValider() > 0" class="count">
            {{ aValider() > 99 ? '99+' : aValider() }}<span class="sr-only"> à valider</span>
          </span>
        </a>
        <a routerLink="/clients" routerLinkActive="active" ariaCurrentWhenActive="page" class="nav-item">
          <span class="material-icons-outlined" aria-hidden="true">folder_shared</span>
          <span class="nav-label">Clients</span>
        </a>

        <ng-container *ngIf="isAdmin()">
          <div class="nav-section-title">Administration</div>
          <a routerLink="/comptables" routerLinkActive="active" ariaCurrentWhenActive="page" class="nav-item">
            <span class="material-icons-outlined" aria-hidden="true">badge</span>
            <span class="nav-label">Comptables</span>
          </a>
        </ng-container>
      </nav>

      <div class="progress-card" *ngIf="total() > 0">
        <div class="progress-head">
          <span>Pièces validées</span>
          <span class="progress-figures">{{ validees() }} / {{ total() }}</span>
        </div>
        <div class="progress-track" role="progressbar" aria-label="Part des pièces validées"
             [attr.aria-valuenow]="progressPct()" aria-valuemin="0" aria-valuemax="100">
          <span class="progress-fill" [style.width.%]="progressPct()"></span>
        </div>
      </div>

      <div class="sidebar-footer">
        <div class="user-info">
          <div class="avatar" aria-hidden="true">{{ getUserInitials() }}<span class="presence"></span></div>
          <div class="user-details">
            <span class="user-name" [title]="userEmail()">{{ userEmail() }}</span>
            <span class="user-role">{{ getRoleLabel() }}</span>
          </div>
        </div>
        <button type="button" class="logout-btn" (click)="logout()" title="Se déconnecter" aria-label="Se déconnecter">
          <span class="material-icons-outlined" aria-hidden="true">logout</span>
        </button>
      </div>
    </aside>
  `,
  styles: [`
    .sidebar {
      width: var(--sidebar-width);
      height: calc(100dvh - 2 * (var(--space-3) + var(--space-2)));
      display: flex;
      flex-direction: column;
      gap: var(--space-3);
      padding: var(--space-2) var(--space-1) 0;
      position: sticky;
      top: calc(var(--space-3) + var(--space-2));
      flex-shrink: 0;
      z-index: 50;
      color: var(--color-text);
    }
    .brand {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      padding: 0 var(--space-2);
      min-height: 36px;
    }
    .logo-box {
      width: 32px;
      height: 32px;
      background: var(--gradient-primary);
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--color-on-primary);
      flex-shrink: 0;
    }
    .logo-box .material-icons-outlined { font-size: 20px; }
    .brand-name {
      flex: 1;
      font-size: 1.125rem;
      font-weight: 600;
      letter-spacing: -0.015em;
    }
    .close-btn {
      display: none;
      width: 40px;
      height: 40px;
      border: none;
      border-radius: var(--radius-sm);
      background: transparent;
      color: var(--color-text-muted);
      cursor: pointer;
      align-items: center;
      justify-content: center;
    }
    .close-btn:hover { background: var(--color-surface-sunken); color: var(--color-text); }

    /* Carte d'espace de travail */
    .workspace {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      padding: 10px var(--space-3);
      margin: 0 var(--space-1);
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-xs);
    }
    .ws-mark {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      background: var(--color-surface-sunken);
      color: var(--color-text-muted);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.875rem;
      font-weight: 600;
      flex-shrink: 0;
    }
    .ws-text { display: flex; flex-direction: column; min-width: 0; line-height: 1.25; }
    .ws-name {
      font-size: 0.875rem;
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .ws-sub { font-size: 0.75rem; color: var(--color-text-subtle); }

    .nav {
      flex: 1;
      padding: var(--space-1);
      display: flex;
      flex-direction: column;
      gap: 2px;
      overflow-y: auto;
    }
    .nav-section-title {
      font-size: 0.8125rem;
      font-weight: 500;
      color: var(--color-text-subtle);
      padding: var(--space-5) var(--space-3) var(--space-2);
    }
    .nav-item {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      min-height: 40px;
      padding: 0 var(--space-3);
      color: var(--color-text-muted);
      text-decoration: none;
      font-size: 0.9375rem;
      font-weight: 450;
      border-radius: 10px;
      transition: background-color var(--dur-fast) ease, color var(--dur-fast) ease;
    }
    .nav-item .material-icons-outlined { font-size: 20px; }
    .nav-label { flex: 1; min-width: 0; }
    .nav-item:hover {
      background-color: var(--color-surface-sunken);
      color: var(--color-text);
    }
    .nav-item.active {
      background-color: var(--color-surface-sunken);
      color: var(--color-text);
      font-weight: 600;
    }
    .nav-item.active .material-icons-outlined { color: var(--color-accent-text); }
    .nav-item:focus-visible { box-shadow: var(--focus-ring); }
    .count {
      min-width: 24px;
      height: 20px;
      padding: 0 7px;
      border-radius: var(--radius-pill);
      background: var(--color-danger);
      color: var(--color-on-primary);
      font-size: 0.6875rem;
      font-weight: 700;
      line-height: 20px;
      text-align: center;
      font-variant-numeric: tabular-nums;
    }

    /* Jauge de progression (équivalent de la carte « crédits ») */
    .progress-card {
      margin: 0 var(--space-1);
      padding: var(--space-3);
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-xs);
    }
    .progress-head {
      display: flex;
      justify-content: space-between;
      gap: var(--space-2);
      font-size: 0.8125rem;
      font-weight: 600;
    }
    .progress-figures {
      font-family: var(--font-mono);
      font-weight: 500;
      color: var(--color-text-muted);
      font-variant-numeric: tabular-nums;
    }
    .progress-track {
      height: 6px;
      margin-top: var(--space-2);
      border-radius: var(--radius-pill);
      background: var(--color-surface-sunken);
      overflow: hidden;
    }
    .progress-fill {
      display: block;
      height: 100%;
      border-radius: inherit;
      background: var(--color-accent);
      transition: width var(--dur-slow) var(--ease-out);
    }

    .sidebar-footer {
      padding: var(--space-3) var(--space-2) var(--space-2);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
    }
    .user-info { display: flex; align-items: center; gap: var(--space-3); min-width: 0; }
    .avatar {
      position: relative;
      width: 36px;
      height: 36px;
      border-radius: 50%;
      background: var(--color-ink);
      color: var(--color-on-ink);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.75rem;
      font-weight: 600;
      flex-shrink: 0;
    }
    .presence {
      position: absolute;
      right: 0;
      bottom: 0;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--color-success);
      border: 2px solid var(--color-frame);
    }
    .user-details { display: flex; flex-direction: column; min-width: 0; line-height: 1.3; }
    .user-name {
      font-size: 0.875rem;
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 128px;
    }
    .user-role { font-size: 0.75rem; color: var(--color-text-subtle); }
    .logout-btn {
      background: none;
      border: none;
      color: var(--color-text-subtle);
      cursor: pointer;
      width: 40px;
      height: 40px;
      flex-shrink: 0;
      border-radius: var(--radius-sm);
      display: flex;
      align-items: center;
      justify-content: center;
      transition: background-color var(--dur-fast) ease, color var(--dur-fast) ease;
    }
    .logout-btn:hover { background-color: var(--color-danger-soft); color: var(--color-danger-text); }

    /* Tiroir hors écran sous 1024 px */
    @media (max-width: 1023px) {
      .sidebar {
        position: fixed;
        left: 0;
        top: 0;
        bottom: 0;
        height: 100dvh;
        padding: var(--space-3);
        background: var(--color-frame);
        transform: translateX(-100%);
        visibility: hidden;
        transition: transform var(--dur-slow) var(--ease-out), visibility 0s linear var(--dur-slow);
        box-shadow: var(--shadow-xl);
      }
      .sidebar.open {
        transform: none;
        visibility: visible;
        transition: transform var(--dur-slow) var(--ease-out), visibility 0s;
      }
      .close-btn { display: inline-flex; }
    }
  `]
})
export class SidebarComponent {
  private authService = inject(AuthService);
  private facturesService = inject(FacturesService);
  readonly layout = inject(LayoutService);

  readonly aValider = signal(0);
  readonly validees = signal(0);
  readonly total = signal(0);
  readonly progressPct = computed(() => (this.total() ? Math.round((this.validees() / this.total()) * 100) : 0));
  readonly cabinetInitial = computed(() => (this.layout.cabinetNom().trim()[0] || 'C').toUpperCase());

  constructor() {
    // Compteurs rafraîchis à chaque navigation (après une validation, par exemple)
    inject(Router).events
      .pipe(
        filter(e => e instanceof NavigationEnd),
        startWith(null),
        takeUntilDestroyed(inject(DestroyRef))
      )
      .subscribe(() => this.refreshCounters());
  }

  private refreshCounters(): void {
    this.facturesService.getStats().subscribe({
      next: stats => {
        const parStatut = stats.par_statut ?? {};
        this.aValider.set(parStatut[StatutFacture.A_VALIDER] ?? 0);
        this.validees.set(parStatut[StatutFacture.VALIDEE] ?? 0);
        this.total.set(Object.values(parStatut).reduce((sum, n) => sum + (n ?? 0), 0));
      },
      error: () => undefined
    });
  }

  isAdmin(): boolean {
    return this.authService.hasRole(Role.ADMIN_CABINET);
  }

  userEmail(): string {
    const user = this.authService.currentUserValue;
    const fullName = [user?.prenom, user?.nom].filter(Boolean).join(' ');
    return fullName || user?.email || 'Utilisateur';
  }

  getUserInitials(): string {
    const user = this.authService.currentUserValue;
    if (user?.prenom && user?.nom) {
      return (user.prenom.charAt(0) + user.nom.charAt(0)).toUpperCase();
    }
    return (user?.email || 'U').substring(0, 2).toUpperCase();
  }

  getRoleLabel(): string {
    const role = this.authService.currentUserValue?.role;
    if (role === Role.ADMIN_CABINET) return 'Admin cabinet';
    if (role === Role.COMPTABLE) return 'Comptable';
    return 'Client';
  }

  logout(): void {
    this.authService.logout();
  }
}
