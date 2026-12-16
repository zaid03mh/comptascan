import { forkJoin } from 'rxjs';
import { Component, OnInit, OnDestroy, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { Subscription } from 'rxjs';
import { FacturesService, FactureStats } from '../factures/factures.service';
import { ClientsService } from '../clients/clients.service';
import { WebSocketService } from '../../core/services/websocket.service';
import { AuthService } from '../../core/auth/auth.service';
import { FactureListItem, StatutFacture } from '../../core/models/facture.model';
import { Client, StatutAcces } from '../../core/models/client.model';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';
import { RiskBadgeComponent } from '../../shared/components/risk-badge/risk-badge.component';
import { MontantPipe } from '../../shared/pipes/montant.pipe';

interface PipelineSegment {
  statut: StatutFacture;
  label: string;
  count: number;
  percent: number;
  height: number;
  tone: string;
}

/** Ordre de lecture du flux : de la réception à la décision. */
const PIPELINE: Array<{ statut: StatutFacture; label: string; tone: string }> = [
  { statut: StatutFacture.RECUE, label: 'Reçues', tone: 'info' },
  { statut: StatutFacture.OCR_EN_COURS, label: 'En lecture', tone: 'processing' },
  { statut: StatutFacture.A_VALIDER, label: 'À valider', tone: 'warning' },
  { statut: StatutFacture.VALIDEE, label: 'Validées', tone: 'success' },
  { statut: StatutFacture.REJETEE, label: 'Rejetées', tone: 'neutral' },
  { statut: StatutFacture.ECHEC_EXTRACTION, label: 'Échecs', tone: 'danger' },
];

/** Étiquette courte (style mono) de chaque type d'événement en direct. */
const EVENT_TAGS: Record<string, string> = {
  upload: 'Dépôt',
  ocr: 'Lecture',
  extracted: 'Extrait',
  warning: 'Alerte',
};

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule, EmptyStateComponent, RiskBadgeComponent, MontantPipe],
  template: `
    <div class="dashboard-page">
      <!-- Accueil -->
      <section class="welcome">
        <div class="welcome-text">
          <span class="welcome-date">{{ today | date:'EEEE d MMMM y':'':'fr' }}</span>
          <h2 class="welcome-title">Bonjour {{ getUserName() }}</h2>
          <p class="welcome-sub" *ngIf="!isLoading">
            <ng-container *ngIf="countAValider > 0; else rienAFaire">
              <strong>{{ countAValider }}</strong> pièce{{ countAValider > 1 ? 's' : '' }} attend{{ countAValider > 1 ? 'ent' : '' }} votre contrôle.
            </ng-container>
            <ng-template #rienAFaire>Aucune pièce n'attend votre contrôle. Tout est à jour.</ng-template>
          </p>
          <p class="welcome-sub" *ngIf="isLoading">Chargement de votre activité…</p>
        </div>
        <a [routerLink]="['/factures']" [queryParams]="{ statut: 'A_VALIDER' }" class="btn btn-primary">
          <span class="material-icons-outlined" aria-hidden="true">fact_check</span>
          <span>Commencer la validation</span>
        </a>
      </section>

      <!-- Indicateurs -->
      <div class="kpi-grid">
        <a class="kpi-card card-interactive tone-warning" [routerLink]="['/factures']" [queryParams]="{ statut: 'A_VALIDER' }">
          <div class="kpi-top">
            <span class="kpi-label">Pièces à valider</span>
            <span class="kpi-icon" aria-hidden="true"><span class="material-icons-outlined">pending_actions</span></span>
          </div>
          <span *ngIf="isLoading" class="skeleton kpi-skeleton"></span>
          <span *ngIf="!isLoading" class="kpi-value">{{ countAValider }}</span>
          <span class="kpi-desc">En attente de vérification</span>
        </a>

        <a class="kpi-card card-interactive tone-success" [routerLink]="['/factures']" [queryParams]="{ statut: 'VALIDEE' }">
          <div class="kpi-top">
            <span class="kpi-label">Volume TTC validé</span>
            <span class="kpi-icon" aria-hidden="true"><span class="material-icons-outlined">payments</span></span>
          </div>
          <span *ngIf="isLoading" class="skeleton kpi-skeleton wide"></span>
          <span *ngIf="!isLoading" class="kpi-value kpi-amount">{{ totalTTC | montant:totalDevise }}</span>
          <span class="kpi-desc">Tous dossiers confondus</span>
        </a>

        <a class="kpi-card card-interactive tone-info" routerLink="/clients">
          <div class="kpi-top">
            <span class="kpi-label">Clients actifs</span>
            <span class="kpi-icon" aria-hidden="true"><span class="material-icons-outlined">folder_shared</span></span>
          </div>
          <span *ngIf="isLoading" class="skeleton kpi-skeleton"></span>
          <span *ngIf="!isLoading" class="kpi-value">{{ clientsCount }}</span>
          <span class="kpi-desc">Dossiers connectés</span>
        </a>

        <a class="kpi-card card-interactive tone-processing" [routerLink]="['/factures']">
          <div class="kpi-top">
            <span class="kpi-label">Reçues aujourd'hui</span>
            <span class="kpi-icon" aria-hidden="true"><span class="material-icons-outlined">today</span></span>
          </div>
          <span *ngIf="isLoading" class="skeleton kpi-skeleton"></span>
          <span *ngIf="!isLoading" class="kpi-value">{{ countAujourdhui }}</span>
          <span class="kpi-desc">Nouvelles pièces de vos clients</span>
        </a>
      </div>

      <div class="main-sections">
        <!-- Flux des pièces : graphique en colonnes -->
        <section class="card flow-card" aria-labelledby="pipeline-title">
          <div class="section-header">
            <div>
              <h3 id="pipeline-title" class="section-title">Flux des pièces</h3>
              <p class="section-sub">Toutes les factures, par étape de traitement</p>
            </div>
            <a [routerLink]="['/factures']" class="btn btn-secondary btn-sm">Toutes les factures</a>
          </div>

          <div *ngIf="isLoading" class="skeleton chart-skeleton"></div>

          <ng-container *ngIf="!isLoading">
            <div class="flow-total">
              <span class="flow-number">{{ pipelineTotal }}</span>
              <span class="flow-unit">pièce{{ pipelineTotal > 1 ? 's' : '' }}</span>
              <span class="delta" *ngIf="countAujourdhui > 0">
                <span class="material-icons-outlined" aria-hidden="true">arrow_upward</span>
                +{{ countAujourdhui }} aujourd'hui
              </span>
            </div>

            <ul class="chart" [attr.aria-label]="pipelineAriaLabel">
              <li *ngFor="let s of pipeline" class="chart-col" [ngClass]="'tone-' + s.tone">
                <a [routerLink]="['/factures']" [queryParams]="{ statut: s.statut }" class="chart-link"
                   [attr.aria-label]="s.label + ' : ' + s.count + ' pièce' + (s.count > 1 ? 's' : '') + ' (' + s.percent + ' %)'">
                  <span class="chart-value">{{ s.count }}</span>
                  <span class="chart-bar" [style.height.%]="s.height"></span>
                </a>
                <span class="chart-label" aria-hidden="true">{{ s.label }}</span>
              </li>
            </ul>
          </ng-container>
        </section>

        <!-- Activité en direct -->
        <section class="card activity-card" aria-labelledby="activite-title">
          <div class="section-header">
            <div>
              <h3 id="activite-title" class="section-title">Activité en direct</h3>
              <p class="section-sub">Dépôts, lectures et extractions</p>
            </div>
            <span class="count-pill" *ngIf="liveEvents.length > 0">{{ liveEvents.length }}</span>
          </div>

          <div class="activity-feed" aria-live="polite" aria-relevant="additions">
            <div *ngIf="liveEvents.length === 0" class="empty-feed">
              <span class="radar" aria-hidden="true"><span class="material-icons-outlined">sensors</span></span>
              <p>En attente d'événements. Les nouvelles pièces de vos clients apparaîtront ici.</p>
            </div>

            <ul class="signals" *ngIf="liveEvents.length > 0">
              <li *ngFor="let ev of liveEvents" class="signal" [ngClass]="ev.type">
                <span class="signal-icon" aria-hidden="true">
                  <span class="material-icons-outlined">{{ ev.icon }}</span>
                </span>
                <div class="signal-body">
                  <div class="signal-head">
                    <span class="signal-tag">{{ tagFor(ev.type) }}</span>
                    <time class="signal-time">{{ ev.time | date:'HH:mm:ss' }}</time>
                  </div>
                  <span class="signal-text">{{ ev.message }}</span>
                </div>
              </li>
            </ul>
          </div>
        </section>
      </div>

      <!-- Pièces à contrôler -->
      <section class="card table-card" aria-labelledby="priorites-title">
        <div class="section-header">
          <div>
            <h3 id="priorites-title" class="section-title">Pièces prioritaires</h3>
            <p class="section-sub">En attente de votre contrôle, les plus risquées d'abord</p>
          </div>
          <a [routerLink]="['/factures']" [queryParams]="{ statut: 'A_VALIDER', tri: 'risque' }" class="btn btn-secondary btn-sm">Tout voir</a>
        </div>

        <div *ngIf="isLoading" class="rows-skeleton" aria-hidden="true">
          <span *ngFor="let r of [1, 2, 3, 4]" class="skeleton row-skeleton"></span>
        </div>

        <app-empty-state
          *ngIf="!isLoading && facturesAValider.length === 0"
          icon="task_alt"
          title="Toutes les pièces sont à jour"
          description="Aucune facture n'est en attente de validation pour le moment.">
        </app-empty-state>

        <div *ngIf="!isLoading && facturesAValider.length > 0" class="table-responsive">
          <table class="table">
            <thead>
              <tr>
                <th scope="col">Client</th>
                <th scope="col">Fournisseur</th>
                <th scope="col" class="col-date">Date</th>
                <th scope="col" class="right">Montant TTC</th>
                <th scope="col">Risque</th>
                <th scope="col"><span class="sr-only">Action</span></th>
              </tr>
            </thead>
            <tbody>
              <tr *ngFor="let f of facturesAValider">
                <td>
                  <div class="cell-client">
                    <span class="client-dot" [style.background]="dotColor(getClientName(f.client_id))" aria-hidden="true"></span>
                    <span class="cell-strong">{{ getClientName(f.client_id) }}</span>
                  </div>
                </td>
                <td>
                  <span *ngIf="f.fournisseur">{{ f.fournisseur }}</span>
                  <span *ngIf="!f.fournisseur" class="muted">Non détecté</span>
                  <span class="cell-sub" *ngIf="f.numero_facture">N° {{ f.numero_facture }}</span>
                </td>
                <td class="nowrap mono-cell col-date">{{ (f.date_facture || f.created_at) | date:'dd/MM/yyyy' }}</td>
                <td class="right cell-strong amount nowrap mono-cell">{{ f.montant_ttc | montant:f.devise }}</td>
                <td>
                  <app-risk-badge [niveau]="f.risque_niveau" [score]="f.risque_score" [motifs]="f.risque_motifs || []" [showScore]="false"></app-risk-badge>
                </td>
                <td class="right">
                  <a [routerLink]="['/factures', f.id, 'validation']" class="btn btn-sm btn-secondary row-action"
                     [attr.aria-label]="'Vérifier la facture ' + (f.fournisseur || '') + ' de ' + getClientName(f.client_id)">
                    Vérifier
                  </a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
  `,
  styles: [`
    .dashboard-page {
      display: flex;
      flex-direction: column;
      gap: var(--space-4);
    }

    /* Accueil */
    .welcome {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: var(--space-4);
      flex-wrap: wrap;
      padding: var(--space-2) 0 var(--space-1);
    }
    .welcome-text { min-width: 0; }
    .welcome-date {
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 0.75rem;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--color-text-subtle);
    }
    .welcome-title {
      font-size: clamp(1.5rem, 2.4vw, 1.875rem);
      font-weight: 600;
      margin: var(--space-1) 0;
    }
    .welcome-sub {
      margin: 0;
      font-size: 0.9375rem;
      color: var(--color-text-muted);
    }
    .welcome-sub strong { color: var(--color-text); }

    /* Indicateurs */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: var(--space-4);
    }
    @media (min-width: 1100px) {
      .kpi-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    }
    @media (max-width: 480px) {
      .kpi-grid { grid-template-columns: minmax(0, 1fr); }
    }
    .kpi-card {
      --tone: var(--color-primary);
      --tone-soft: var(--color-primary-soft);
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
      padding: var(--space-4) var(--space-5);
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-lg);
      color: inherit;
      text-decoration: none;
    }
    .tone-warning { --tone: var(--color-accent-text); --tone-soft: var(--color-accent-soft); }
    .tone-info { --tone: var(--color-info-text); --tone-soft: var(--color-info-soft); }
    .tone-success { --tone: var(--color-success-text); --tone-soft: var(--color-success-soft); }
    .tone-processing { --tone: var(--color-processing); --tone-soft: var(--color-processing-soft); }
    .tone-neutral { --tone: var(--color-text-subtle); --tone-soft: var(--color-neutral-soft); }
    .tone-danger { --tone: var(--color-danger-text); --tone-soft: var(--color-danger-soft); }
    .kpi-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
    }
    .kpi-label {
      font-size: 0.875rem;
      font-weight: 500;
      color: var(--color-text-muted);
    }
    .kpi-icon {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: var(--tone-soft);
      color: var(--tone);
    }
    .kpi-value {
      font-size: 2rem;
      line-height: 1.1;
      font-weight: 600;
      letter-spacing: -0.02em;
      color: var(--color-text);
      white-space: nowrap;
    }
    .kpi-value.kpi-amount { font-size: 1.5rem; line-height: 1.5; }
    .kpi-skeleton { height: 35px; width: 64px; }
    .kpi-skeleton.wide { width: 160px; }
    .kpi-desc { font-size: 0.8125rem; color: var(--color-text-subtle); }

    /* En-têtes de carte */
    .section-header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: var(--space-3);
      margin-bottom: var(--space-4);
    }
    .section-title {
      font-size: 1rem;
      font-weight: 600;
      color: var(--color-text);
      margin: 0 0 2px;
    }
    .section-sub {
      font-size: 0.8125rem;
      color: var(--color-text-subtle);
      margin: 0;
    }
    .count-pill {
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
    }

    /* Zone principale : flux + activité */
    .main-sections {
      display: grid;
      grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
      gap: var(--space-4);
      align-items: stretch;
    }
    @media (max-width: 1199px) {
      .main-sections { grid-template-columns: minmax(0, 1fr); }
    }

    /* Flux : total + colonnes */
    .flow-total {
      display: flex;
      align-items: baseline;
      flex-wrap: wrap;
      gap: var(--space-2) var(--space-3);
      margin-bottom: var(--space-4);
    }
    .flow-number {
      font-size: 2.25rem;
      line-height: 1;
      font-weight: 600;
      letter-spacing: -0.03em;
      font-variant-numeric: tabular-nums;
    }
    .flow-unit { color: var(--color-text-subtle); font-size: 0.9375rem; }
    .delta {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      color: var(--color-success-text);
      font-size: 0.8125rem;
      font-weight: 600;
    }
    .delta .material-icons-outlined { font-size: 16px; }

    .chart {
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: var(--space-3);
      position: relative;
      /* Quadrillage pointillé : 4 intervalles sur la hauteur des colonnes (220 px) */
      background-image: linear-gradient(to bottom, var(--color-border) 1px, transparent 1px);
      background-size: 100% 55px;
      background-repeat: repeat-y;
      background-position: 0 0;
    }
    .chart-col {
      --tone: var(--color-primary);
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .chart-link {
      position: relative;
      display: flex;
      flex-direction: column;
      justify-content: flex-end;
      align-items: center;
      height: 220px;
      text-decoration: none;
      color: var(--color-text);
      border-radius: var(--radius-sm);
      gap: 6px;
    }
    .chart-value {
      font-family: var(--font-mono);
      font-size: 0.8125rem;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }
    .chart-bar {
      display: block;
      width: 100%;
      max-width: 72px;
      min-height: 3px;
      border-radius: 8px 8px 2px 2px;
      background: var(--tone);
      opacity: 0.92;
      transition: opacity var(--dur-fast) ease, height var(--dur-slow) var(--ease-out);
    }
    .chart-link:hover .chart-bar { opacity: 1; }
    .chart-link:focus-visible { box-shadow: var(--focus-ring); }
    .chart-label {
      margin-top: var(--space-2);
      text-align: center;
      font-family: var(--font-mono);
      font-size: 0.6875rem;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      color: var(--color-text-subtle);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .chart-skeleton { height: 300px; }
    .tone-info.chart-col { --tone: var(--chart-4); }
    .tone-processing.chart-col { --tone: var(--chart-2); }
    .tone-warning.chart-col { --tone: var(--chart-1); }
    .tone-success.chart-col { --tone: var(--chart-3); }
    .tone-neutral.chart-col { --tone: var(--chart-5); }
    .tone-danger.chart-col { --tone: var(--color-danger); }

    /* Activité : cartes « signaux » */
    .activity-feed {
      max-height: 400px;
      overflow-y: auto;
      margin: 0 calc(-1 * var(--space-1));
      padding: 0 var(--space-1);
    }
    .signals {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
    }
    .signal {
      --sig: var(--color-info-text);
      --sig-soft: var(--color-info-soft);
      display: flex;
      align-items: flex-start;
      gap: var(--space-3);
      padding: var(--space-3);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      animation: page-enter var(--dur-base) var(--ease-out) both;
    }
    .signal:first-child { background: var(--color-surface-muted); }
    .signal.ocr { --sig: var(--color-processing); --sig-soft: var(--color-processing-soft); }
    .signal.extracted { --sig: var(--color-success-text); --sig-soft: var(--color-success-soft); }
    .signal.warning { --sig: var(--color-accent-text); --sig-soft: var(--color-accent-soft); }
    .signal-icon {
      width: 34px;
      height: 34px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      background: var(--sig-soft);
      color: var(--sig);
    }
    .signal-icon .material-icons-outlined { font-size: 18px; }
    .signal-body { display: flex; flex-direction: column; gap: 2px; min-width: 0; flex: 1; }
    .signal-head { display: flex; justify-content: space-between; gap: var(--space-2); }
    .signal-tag {
      font-family: var(--font-mono);
      font-size: 0.6875rem;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--sig);
      font-weight: 500;
    }
    .signal-time {
      font-family: var(--font-mono);
      font-size: 0.6875rem;
      color: var(--color-text-subtle);
      font-variant-numeric: tabular-nums;
    }
    .signal-text { font-size: 0.875rem; color: var(--color-text); }
    .empty-feed {
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      padding: var(--space-6) var(--space-4);
      color: var(--color-text-muted);
      font-size: 0.875rem;
    }
    .empty-feed p { margin: var(--space-3) 0 0; max-width: 280px; }
    .radar {
      position: relative;
      width: 56px;
      height: 56px;
      border-radius: 50%;
      background: var(--color-accent-soft);
      color: var(--color-accent-text);
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .radar::after {
      content: '';
      position: absolute;
      inset: 0;
      border-radius: 50%;
      border: 2px solid var(--color-accent-border);
      animation: radar 2.4s var(--ease-out) infinite;
    }
    @keyframes radar {
      from { transform: scale(1); opacity: 1; }
      to { transform: scale(1.7); opacity: 0; }
    }

    /* Tableau */
    .table-card .table { min-width: 560px; }
    .table-card .table th, .table-card .table td { padding-left: var(--space-3); padding-right: var(--space-3); }
    @media (max-width: 1279px) {
      .col-date { display: none; }
    }
    .right { text-align: right; }
    .nowrap { white-space: nowrap; }
    .muted { color: var(--color-text-subtle); }
    .mono-cell {
      font-family: var(--font-mono);
      font-size: 0.875rem;
      font-variant-numeric: tabular-nums;
    }
    .cell-client { display: flex; align-items: center; gap: var(--space-3); }
    .client-dot {
      width: 10px;
      height: 10px;
      border-radius: 3px;
      flex-shrink: 0;
    }
    .cell-strong { font-weight: 600; color: var(--color-text); }
    .cell-sub { display: block; font-size: 0.75rem; color: var(--color-text-subtle); }
    .tag {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 24px;
      padding: 0 10px;
      border: 1px solid var(--color-border-strong);
      border-radius: 8px;
      font-family: var(--font-mono);
      font-size: 0.6875rem;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      color: var(--color-text-muted);
      white-space: nowrap;
    }
    .tag-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--color-text-subtle); }
    .tag-warning .tag-dot { background: var(--chart-1); }
    .row-action { transition: background-color var(--dur-fast) ease, color var(--dur-fast) ease, border-color var(--dur-fast) ease; }
    tr:hover .row-action, tr:focus-within .row-action {
      background-color: var(--color-primary);
      border-color: var(--color-primary);
      color: var(--color-on-primary);
    }
    .rows-skeleton { display: flex; flex-direction: column; gap: var(--space-2); }
    .row-skeleton { height: 52px; }

    @media (max-width: 640px) {
      .welcome .btn { width: 100%; }
      .chart { gap: var(--space-1); }
      .chart-label { font-size: 0.625rem; letter-spacing: 0.02em; }
    }
  `]
})
export class DashboardComponent implements OnInit, OnDestroy {
  private facturesService = inject(FacturesService);
  private clientsService = inject(ClientsService);
  private wsService = inject(WebSocketService);
  private authService = inject(AuthService);

  private wsSub?: Subscription;

  public readonly today = new Date();
  public isLoading = true;
  public facturesAValider: FactureListItem[] = [];
  public countAujourdhui = 0;
  public totalDevise = 'MAD';
  public clientsMap: Map<string, string> = new Map();
  public countAValider = 0;
  public totalTTC = 0;
  public clientsCount = 0;

  public pipeline: PipelineSegment[] = [];
  public pipelineTotal = 0;
  public pipelineAriaLabel = '';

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
    return user?.prenom || user?.email?.split('@')[0] || '';
  }

  getClientName(clientId: string): string {
    return this.clientsMap.get(clientId) || 'Client ' + clientId.substring(0, 6);
  }

  tagFor(type: string): string {
    return EVENT_TAGS[type] ?? 'Info';
  }

  /** Couleur de repère stable pour un client (même nom, même couleur). */
  dotColor(name: string): string {
    let hash = 0;
    for (const ch of name) {
      hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
    }
    return `var(--chart-${(hash % 5) + 1})`;
  }

  /** silent : rafraîchissement en direct, sans réafficher les squelettes. */
  loadData(silent = false): void {
    if (!silent) {
      this.isLoading = true;
    }

    this.clientsService.getClients().subscribe({
      next: (clients: Client[]) => {
        this.clientsCount = clients.filter(c => c.statut === StatutAcces.ACTIF).length;
        clients.forEach(c => this.clientsMap.set(c.id, c.nom));

        // Factures à valider (8 plus récentes) et compteurs calculés côté serveur
        forkJoin({
          aValider: this.facturesService.getFacturesPage({ statut: StatutFacture.A_VALIDER, limit: 8, tri: 'risque' }),
          stats: this.facturesService.getStats()
        }).subscribe({
          next: ({ aValider, stats }) => {
            this.isLoading = false;
            this.facturesAValider = aValider.items;
            this.countAValider = aValider.total;
            this.countAujourdhui = stats.recues_aujourdhui;
            this.totalTTC = stats.total_ttc_valide;
            this.totalDevise = 'MAD';
            this.buildPipeline(stats);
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

  private buildPipeline(stats: FactureStats): void {
    const counts = PIPELINE.map(p => ({ ...p, count: stats.par_statut?.[p.statut] ?? 0 }));
    this.pipelineTotal = counts.reduce((sum, p) => sum + p.count, 0);
    const max = Math.max(1, ...counts.map(p => p.count));
    this.pipeline = counts.map(p => ({
      ...p,
      percent: this.pipelineTotal ? Math.round((p.count / this.pipelineTotal) * 100) : 0,
      // Les colonnes laissent de la place au chiffre affiché au-dessus
      height: p.count ? Math.max(4, Math.round((p.count / max) * 85)) : 0
    }));
    this.pipelineAriaLabel = 'Répartition des pièces : ' +
      this.pipeline.map(p => `${p.label} ${p.count}`).join(', ');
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
        message = 'Lecture OCR terminée pour une pièce';
      } else if (event.event === 'invoice.extracted') {
        type = 'extracted';
        icon = 'check_circle';
        message = `Facture ${event.fournisseur ? event.fournisseur + ' ' : ''}extraite, prête à valider`;
        this.loadData(true);
      } else if (event.event === 'client.suspended') {
        type = 'warning';
        icon = 'pause_circle';
        message = 'Accès client suspendu';
      }

      this.liveEvents.unshift({ type, icon, message, time: new Date() });

      if (this.liveEvents.length > 15) {
        this.liveEvents.pop();
      }
    });
  }
}
