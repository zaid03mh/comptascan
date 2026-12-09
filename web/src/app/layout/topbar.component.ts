import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { WebSocketService } from '../core/services/websocket.service';
import { ApiService } from '../core/services/api.service';

@Component({
  selector: 'app-topbar',
  standalone: true,
  imports: [CommonModule],
  template: `
    <header class="topbar">
      <div class="topbar-left">
        <h1 class="page-title">{{ title }}</h1>
      </div>

      <div class="topbar-right">
        <!-- Live WebSocket Indicator -->
        <div class="live-pill" [class.connected]="isConnected$ | async">
          <span class="live-dot"></span>
          <span>{{ (isConnected$ | async) ? 'Temps réel actif' : 'Reconnexion...' }}</span>
        </div>

        <!-- Cabinet Badge -->
        <div class="cabinet-tag">
          <span class="material-icons-outlined">business</span>
          <span>{{ cabinetNom }}</span>
        </div>
      </div>
    </header>
  `,
  styles: [`
    .topbar {
      height: 70px;
      background-color: var(--color-surface);
      border-bottom: 1px solid var(--color-border);
      padding: 0 32px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      position: sticky;
      top: 0;
      z-index: 10;
    }
    .page-title {
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0;
    }
    .topbar-right {
      display: flex;
      align-items: center;
      gap: 16px;
    }
    .live-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 12px;
      background-color: var(--color-warning-soft);
      color: var(--color-warning-text);
      border-radius: 9999px;
      font-size: 0.78rem;
      font-weight: 600;
      transition: all 0.2s;
    }
    .live-pill.connected {
      background-color: var(--color-success-soft);
      color: var(--color-success-text);
    }
    .live-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background-color: currentColor;
    }
    .cabinet-tag {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 14px;
      background-color: var(--color-surface-muted);
      border: 1px solid var(--color-border);
      border-radius: 8px;
      font-size: 0.85rem;
      font-weight: 500;
      color: var(--color-text);
    }
  `]
})
export class TopbarComponent implements OnInit {
  private wsService = inject(WebSocketService);
  private api = inject(ApiService);
  public isConnected$ = this.wsService.isConnected$;
  public title = 'Espace de travail';
  public cabinetNom = 'Cabinet';

  ngOnInit(): void {
    this.api.get<{ nom: string }>('/api/cabinets/current').subscribe({
      next: cabinet => (this.cabinetNom = cabinet.nom),
      error: () => undefined
    });
  }
}

