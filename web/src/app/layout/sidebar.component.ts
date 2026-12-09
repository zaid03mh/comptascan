import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { AuthService } from '../core/auth/auth.service';
import { Role } from '../core/models/user.model';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [CommonModule, RouterModule],
  template: `
    <aside class="sidebar">
      <!-- Brand Logo -->
      <div class="brand">
        <div class="logo-box">
          <span class="material-icons-outlined">document_scanner</span>
        </div>
        <div class="brand-text">
          <span class="brand-name">ComptaScan</span>
          <span class="brand-subtitle">Espace cabinet</span>
        </div>
      </div>

      <!-- Navigation -->
      <nav class="nav">
        <div class="nav-section-title">Menu</div>
        <a routerLink="/dashboard" routerLinkActive="active" class="nav-item">
          <span class="material-icons-outlined">dashboard</span>
          <span>Tableau de bord</span>
        </a>

        <a routerLink="/clients" routerLinkActive="active" class="nav-item">
          <span class="material-icons-outlined">folder_shared</span>
          <span>Clients</span>
        </a>

        <a routerLink="/factures" routerLinkActive="active" class="nav-item">
          <span class="material-icons-outlined">receipt_long</span>
          <span>Factures</span>
        </a>

        <div *ngIf="isAdmin()" class="nav-section-title nav-section-spaced">Administration</div>
        <a *ngIf="isAdmin()" routerLink="/comptables" routerLinkActive="active" class="nav-item">
          <span class="material-icons-outlined">badge</span>
          <span>Comptables</span>
        </a>
      </nav>

      <!-- User footer -->
      <div class="sidebar-footer">
        <div class="user-info">
          <div class="avatar">{{ getUserInitials() }}</div>
          <div class="user-details">
            <span class="user-name">{{ userEmail() }}</span>
            <span class="user-role">{{ getRoleLabel() }}</span>
          </div>
        </div>
        <button class="logout-btn" (click)="logout()" title="Déconnexion" aria-label="Se déconnecter">
          <span class="material-icons-outlined">logout</span>
        </button>
      </div>
    </aside>
  `,
  styles: [`
    .sidebar {
      width: 256px;
      height: 100vh;
      background-color: var(--color-surface);
      color: var(--color-text);
      display: flex;
      flex-direction: column;
      border-right: 1px solid var(--color-border);
      position: sticky;
      top: 0;
      flex-shrink: 0;
    }
    .brand {
      height: 72px;
      display: flex;
      align-items: center;
      gap: var(--space-3);
      padding: 0 var(--space-5);
      border-bottom: 1px solid var(--color-border);
    }
    .logo-box {
      width: 40px;
      height: 40px;
      background: var(--color-primary);
      border-radius: var(--radius-md);
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--color-on-primary);
    }
    .brand-text {
      display: flex;
      flex-direction: column;
    }
    .brand-name {
      font-size: 1.125rem;
      font-weight: 700;
      letter-spacing: -0.01em;
      color: var(--color-text);
    }
    .brand-subtitle {
      font-size: 0.75rem;
      color: var(--color-text-muted);
    }
    .nav {
      flex: 1;
      padding: var(--space-5) var(--space-3);
      display: flex;
      flex-direction: column;
      gap: var(--space-1);
      overflow-y: auto;
    }
    .nav-section-title {
      font-size: 0.75rem;
      font-weight: 600;
      color: var(--color-text-muted);
      letter-spacing: 0.06em;
      padding: 0 var(--space-3) var(--space-2) var(--space-3);
    }
    .nav-section-spaced {
      margin-top: var(--space-5);
    }
    .nav-item {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      min-height: 44px;
      padding: 0 var(--space-3);
      color: var(--color-text-muted);
      text-decoration: none;
      font-size: 0.9375rem;
      font-weight: 500;
      border-radius: var(--radius-sm);
      transition: background-color 0.15s ease, color 0.15s ease;
    }
    .nav-item:hover {
      background-color: var(--color-surface-muted);
      color: var(--color-text);
    }
    .nav-item.active {
      background-color: var(--color-primary-soft);
      color: var(--color-primary);
      font-weight: 600;
    }
    .sidebar-footer {
      padding: var(--space-4);
      border-top: 1px solid var(--color-border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
    }
    .user-info {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      min-width: 0;
    }
    .avatar {
      width: 36px;
      height: 36px;
      border-radius: 50%;
      background-color: var(--color-primary-soft);
      color: var(--color-primary);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.8125rem;
      font-weight: 700;
      flex-shrink: 0;
    }
    .user-details {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .user-name {
      font-size: 0.875rem;
      font-weight: 600;
      color: var(--color-text);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 140px;
    }
    .user-role {
      font-size: 0.75rem;
      color: var(--color-text-muted);
    }
    .logout-btn {
      background: none;
      border: none;
      color: var(--color-text-muted);
      cursor: pointer;
      width: 40px;
      height: 40px;
      border-radius: var(--radius-sm);
      display: flex;
      align-items: center;
      justify-content: center;
      transition: background-color 0.15s ease, color 0.15s ease;
    }
    .logout-btn:hover {
      background-color: var(--color-danger-soft);
      color: var(--color-danger);
    }
  `]
})
export class SidebarComponent {
  private authService = inject(AuthService);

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
    if (role === Role.ADMIN_CABINET) return 'Admin Cabinet';
    if (role === Role.COMPTABLE) return 'Comptable';
    return 'Client';
  }

  logout(): void {
    this.authService.logout();
  }
}

