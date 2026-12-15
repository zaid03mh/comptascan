import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { NavigationEnd, Router } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { filter, map, startWith } from 'rxjs/operators';
import { WebSocketService } from '../core/services/websocket.service';
import { ApiService } from '../core/services/api.service';
import { LayoutService } from '../core/services/layout.service';

/** Titre affiché selon le début de l'URL (le plus spécifique d'abord). */
const PAGE_TITLES: Array<[RegExp, string]> = [
  [/^\/factures\/[^/]+\/validation/, 'Validation de facture'],
  [/^\/factures/, 'Factures'],
  [/^\/clients/, 'Clients'],
  [/^\/comptables/, 'Comptables'],
  [/^\/dashboard/, 'Tableau de bord'],
];

@Component({
  selector: 'app-topbar',
  standalone: true,
  imports: [CommonModule],
  template: `
    <header class="topbar">
      <div class="topbar-left">
        <button type="button" class="icon-btn menu-btn" (click)="layout.toggleNav()"
                [attr.aria-expanded]="layout.navOpen()" aria-label="Ouvrir le menu">
          <span class="material-icons-outlined" aria-hidden="true">menu</span>
        </button>
        <nav class="crumbs" aria-label="Fil d'Ariane">
          <span class="crumb-parent" [title]="layout.cabinetNom()">{{ layout.cabinetNom() }}</span>
          <span class="crumb-sep" aria-hidden="true">/</span>
          <h1 class="page-title">{{ title() }}</h1>
        </nav>
      </div>

      <div class="topbar-right">
        <div class="live-pill" [class.connected]="isConnected$ | async" role="status" aria-live="polite">
          <span class="live-dot" aria-hidden="true"></span>
          <span class="live-label">{{ (isConnected$ | async) ? 'Temps réel' : 'Reconnexion…' }}</span>
        </div>
      </div>
    </header>
  `,
  styles: [`
    .topbar {
      height: var(--topbar-height);
      background-color: var(--color-topbar);
      backdrop-filter: saturate(180%) blur(12px);
      -webkit-backdrop-filter: saturate(180%) blur(12px);
      border-radius: var(--radius-xl) var(--radius-xl) 0 0;
      padding: 0 var(--space-6);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-4);
      position: sticky;
      top: 0;
      z-index: 30;
    }
    .topbar-left {
      display: flex;
      align-items: center;
      gap: var(--space-2);
      min-width: 0;
    }
    .menu-btn {
      display: none;
      margin-left: calc(-1 * var(--space-2));
    }
    .crumbs {
      display: flex;
      align-items: baseline;
      gap: var(--space-3);
      min-width: 0;
    }
    .crumb-parent {
      font-size: 0.9375rem;
      color: var(--color-text-subtle);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 220px;
    }
    .crumb-sep {
      color: var(--color-border-strong);
      font-size: 1rem;
    }
    .page-title {
      font-size: 1.1875rem;
      font-weight: 600;
      color: var(--color-text);
      margin: 0;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .topbar-right {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      flex-shrink: 0;
    }
    /* Pastille d'état : liseré neutre, point coloré (l'état est aussi écrit en toutes lettres) */
    .live-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      height: 32px;
      padding: 0 var(--space-3);
      background-color: var(--color-surface);
      border: 1px solid var(--color-border);
      color: var(--color-text-muted);
      border-radius: var(--radius-sm);
      font-size: 0.8125rem;
      font-weight: 500;
    }
    .live-dot {
      position: relative;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background-color: var(--color-warning);
    }
    .live-pill.connected .live-dot {
      background-color: var(--color-success);
    }
    .live-pill.connected .live-dot::after {
      content: '';
      position: absolute;
      inset: 0;
      border-radius: 50%;
      background: var(--color-success);
      animation: live-pulse 2s var(--ease-out) infinite;
    }
    @keyframes live-pulse {
      from { transform: scale(1); opacity: 0.6; }
      to { transform: scale(2.6); opacity: 0; }
    }

    @media (max-width: 1023px) {
      .topbar {
        padding: 0 var(--space-4);
        border-radius: 0;
        border-bottom: 1px solid var(--color-border);
      }
      .menu-btn { display: inline-flex; }
    }
    @media (max-width: 640px) {
      .crumb-parent, .crumb-sep { display: none; }
      .live-label {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        white-space: nowrap;
      }
      .live-pill { padding: 0 10px; }
    }
  `]
})
export class TopbarComponent implements OnInit {
  private wsService = inject(WebSocketService);
  private api = inject(ApiService);
  private router = inject(Router);
  readonly layout = inject(LayoutService);
  public isConnected$ = this.wsService.isConnected$;

  readonly title = toSignal(
    this.router.events.pipe(
      filter(e => e instanceof NavigationEnd),
      map(() => this.router.url),
      startWith(this.router.url),
      map(url => PAGE_TITLES.find(([re]) => re.test(url))?.[1] ?? 'Espace de travail')
    ),
    { requireSync: true }
  );

  ngOnInit(): void {
    this.api.get<{ nom: string }>('/api/cabinets/current').subscribe({
      next: cabinet => this.layout.cabinetNom.set(cabinet.nom),
      error: () => undefined
    });
  }
}
