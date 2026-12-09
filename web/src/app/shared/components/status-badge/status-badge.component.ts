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
      padding: 3px 10px;
      border-radius: 9999px;
      font-size: 0.75rem;
      font-weight: 600;
      letter-spacing: 0.025em;
      text-transform: uppercase;
      white-space: nowrap;
    }
    .dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background-color: currentColor;
    }
    .badge-success {
      background-color: var(--color-success-soft);
      color: var(--color-success-text);
    }
    .badge-warning {
      background-color: var(--color-warning-soft);
      color: var(--color-warning-text);
    }
    .badge-danger {
      background-color: var(--color-danger-soft);
      color: var(--color-danger-text);
    }
    .badge-info {
      background-color: var(--color-primary-soft);
      color: var(--color-primary);
    }
    .badge-purple {
      background-color: var(--color-neutral-soft);
      color: var(--color-neutral);
    }
    .badge-neutral {
      background-color: var(--color-surface-muted);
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

