import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RisqueNiveau } from '../../../core/models/facture.model';

/**
 * Niveau de risque d'une facture (calculé par invoice-service, app/services/risk.py).
 * Le niveau est écrit en toutes lettres (pas seulement une couleur) et les motifs
 * sont lisibles au survol et par les lecteurs d'écran.
 */
@Component({
  selector: 'app-risk-badge',
  standalone: true,
  imports: [CommonModule],
  template: `
    <span class="risk" [ngClass]="'risk-' + niveauCss" [attr.title]="tooltip || null">
      <span class="bars" aria-hidden="true">
        <i [class.on]="filled >= 1"></i><i [class.on]="filled >= 2"></i><i [class.on]="filled >= 3"></i>
      </span>
      <span>{{ label }}</span>
      <span *ngIf="score !== null && score !== undefined && showScore" class="score">{{ score }}</span>
      <span class="sr-only" *ngIf="motifs?.length">. Motifs : {{ motifs.join(' ; ') }}</span>
    </span>
  `,
  styles: [`
    .risk {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 24px;
      padding: 0 9px;
      border-radius: var(--radius-pill);
      border: 1px solid transparent;
      font-size: 0.75rem;
      font-weight: 600;
      white-space: nowrap;
      line-height: 1;
    }
    .bars { display: inline-flex; align-items: flex-end; gap: 2px; height: 10px; }
    .bars i { width: 3px; border-radius: 1px; background: currentColor; opacity: .25; }
    .bars i:nth-child(1) { height: 4px; }
    .bars i:nth-child(2) { height: 7px; }
    .bars i:nth-child(3) { height: 10px; }
    .bars i.on { opacity: 1; }
    .score {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-weight: 500;
      opacity: .8;
    }
    .risk-eleve { background: var(--color-danger-soft); border-color: var(--color-danger-border); color: var(--color-danger-text); }
    .risk-moyen { background: var(--color-warning-soft); border-color: var(--color-warning-border); color: var(--color-warning-text); }
    .risk-faible { background: var(--color-success-soft); border-color: var(--color-success-border); color: var(--color-success-text); }
    .risk-inconnu { background: var(--color-surface-muted); border-color: var(--color-border); color: var(--color-text-muted); }
  `]
})
export class RiskBadgeComponent {
  @Input() niveau: RisqueNiveau | null | undefined = 'INCONNU';
  @Input() score: number | null | undefined = null;
  @Input() motifs: string[] = [];
  @Input() showScore = true;

  get niveauCss(): string {
    return (this.niveau || 'INCONNU').toLowerCase();
  }

  get filled(): number {
    return { ELEVE: 3, MOYEN: 2, FAIBLE: 1, INCONNU: 0 }[this.niveau || 'INCONNU'];
  }

  get label(): string {
    return {
      ELEVE: 'Risque élevé',
      MOYEN: 'Risque moyen',
      FAIBLE: 'Risque faible',
      INCONNU: 'Non évalué'
    }[this.niveau || 'INCONNU'];
  }

  get tooltip(): string {
    return (this.motifs || []).join('\n');
  }
}
