import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-status-badge',
  standalone: true,
  imports: [CommonModule],
  template: `
    <span class="badge" [ngClass]="getBadgeClass()">
      <span class="dot"></span>
      {{ getLabel() }}
    </span>
  `,
  styles: [`
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 24px;
      padding: 0 10px;
      border-radius: var(--radius-pill);
      border: 1px solid transparent;
      font-size: 0.75rem;
      font-weight: 600;
      line-height: 1;
      white-space: nowrap;
    }
    .dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background-color: currentColor;
      flex-shrink: 0;
    }
    .badge-success {
      background-color: var(--color-success-soft);
      border-color: var(--color-success-border);
      color: var(--color-success-text);
    }
    .badge-warning {
      background-color: var(--color-warning-soft);
      border-color: var(--color-warning-border);
      color: var(--color-warning-text);
    }
    .badge-danger {
      background-color: var(--color-danger-soft);
      border-color: var(--color-danger-border);
      color: var(--color-danger-text);
    }
    .badge-info {
      background-color: var(--color-info-soft);
      border-color: var(--color-info-border);
      color: var(--color-info-text);
    }
    /* Traitement automatique en cours : point animé */
    .badge-purple {
      background-color: var(--color-processing-soft);
      color: var(--color-processing);
    }
    .badge-purple .dot {
      animation: badge-pulse 1.2s ease-in-out infinite;
    }
    @keyframes badge-pulse {
      50% { opacity: 0.3; }
    }
    .badge-neutral {
      background-color: var(--color-surface-muted);
      border-color: var(--color-border);
      color: var(--color-text-muted);
    }
  `]
})
export class StatusBadgeComponent {
  @Input({ required: true }) status: string = '';

  getBadgeClass(): string {
    switch (this.status) {
      case 'VALIDEE':
      case 'ACTIF':
        return 'badge-success';
      case 'A_VALIDER':
      case 'SUSPENDU':
        return 'badge-warning';
      case 'RECUE':
        return 'badge-info';
      case 'OCR_EN_COURS':
        return 'badge-purple';
      case 'REJETEE':
      case 'REVOQUE':
      case 'ECHEC_EXTRACTION':
        return 'badge-danger';
      default:
        return 'badge-neutral';
    }
  }

  getLabel(): string {
    switch (this.status) {
      case 'VALIDEE': return 'Validée';
      case 'A_VALIDER': return 'À valider';
      case 'RECUE': return 'Reçue';
      case 'OCR_EN_COURS': return 'OCR en cours';
      case 'REJETEE': return 'Rejetée';
      case 'ECHEC_EXTRACTION': return 'Échec';
      case 'ACTIF': return 'Actif';
      case 'SUSPENDU': return 'Suspendu';
      case 'REVOQUE': return 'Révoqué';
      default: return this.status;
    }
  }
}

