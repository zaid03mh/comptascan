import { Component, OnDestroy, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormArray, FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { switchMap } from 'rxjs';
import { FacturesService } from './factures.service';
import { Facture, FactureCorrectionPayload, LigneFacture, StatutFacture } from '../../core/models/facture.model';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge.component';
import { RiskBadgeComponent } from '../../shared/components/risk-badge/risk-badge.component';
import { ConfirmDialogComponent } from '../../shared/components/confirm-dialog/confirm-dialog.component';

@Component({
  selector: 'app-facture-validation',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule, MatDialogModule, StatusBadgeComponent, RiskBadgeComponent],
  template: `
    <div class="validation-container">
      <!-- Top header bar -->
      <div class="top-nav">
        <div class="nav-left">
          <a routerLink="/factures" class="btn btn-sm btn-secondary back-btn">
            <span class="material-icons-outlined">arrow_back</span>
            <span>Retour</span>
          </a>
          <div>
            <h2 class="piece-title">Vérification de pièce comptable</h2>
            <p class="piece-sub" *ngIf="facture">
              Fichier : {{ facture.filename }} &bull; Reçu le {{ facture.created_at | date:'dd/MM/yyyy HH:mm' }}
            </p>
          </div>
        </div>

        <div class="nav-right" *ngIf="facture">
          <app-status-badge [status]="facture.statut"></app-status-badge>
        </div>
      </div>

      <!-- Loading / Error -->
      <div *ngIf="isLoading" class="loading-state">
        <div class="spinner"></div>
        <span>Chargement du justificatif et de l'extraction...</span>
      </div>

      <div *ngIf="!isLoading && !facture" class="error-state">
        <span class="material-icons-outlined">error_outline</span>
        <span>{{ errorMessage || 'Impossible de charger cette pièce.' }}</span>
      </div>

      <!-- Split View Layout -->
      <div *ngIf="!isLoading && facture" class="split-view">
        <!-- Left: Document Viewer -->
        <div class="viewer-pane">
          <div class="viewer-toolbar">
            <div class="zoom-controls">
              <button type="button" class="tool-btn" (click)="zoomOut()" title="Zoom -" aria-label="Zoom arrière">
                <span class="material-icons-outlined">zoom_out</span>
              </button>
              <span class="zoom-label">{{ zoomLevel }}%</span>
              <button type="button" class="tool-btn" (click)="zoomIn()" title="Zoom +" aria-label="Zoom avant">
                <span class="material-icons-outlined">zoom_in</span>
              </button>
              <button type="button" class="tool-btn" (click)="rotate()" title="Faire pivoter" aria-label="Faire pivoter">
                <span class="material-icons-outlined">rotate_right</span>
              </button>
              <button type="button" class="tool-btn" (click)="resetView()" title="Réinitialiser" aria-label="Réinitialiser l'affichage">
                <span class="material-icons-outlined">restart_alt</span>
              </button>
            </div>
            <a *ngIf="imageUrl" [href]="imageUrl" target="_blank" rel="noopener" class="tool-btn download-btn" title="Ouvrir l'original" aria-label="Ouvrir l'original">
              <span class="material-icons-outlined">open_in_new</span>
            </a>
          </div>

          <div class="image-viewport">
            <img
              *ngIf="imageUrl; else noImage"
              [src]="imageUrl"
              alt="Pièce comptable"
              class="document-image"
              [style.transform]="'scale(' + (zoomLevel / 100) + ') rotate(' + rotation + 'deg)'"
            />
            <ng-template #noImage>
              <div class="image-placeholder">
                <span class="material-icons-outlined">{{ imageError ? 'broken_image' : 'hourglass_empty' }}</span>
                <span>{{ imageError ? "Image du justificatif indisponible" : "Chargement de l'image..." }}</span>
              </div>
            </ng-template>
          </div>
        </div>

        <!-- Right: Extracted Data & Validation Form -->
        <div class="form-pane">
          <div class="form-card">
            <!-- Confidence & Arithmetic Alert -->
            <div class="ai-status-card" [class.valid]="isArithmeticValid()" [class.warning]="!isArithmeticValid()">
              <div class="ai-icon">
                <span class="material-icons-outlined">{{ isArithmeticValid() ? 'verified' : 'warning' }}</span>
              </div>
              <div class="ai-text">
                <div class="ai-title">
                  <span *ngIf="confidenceScore !== null">Confiance IA : {{ (confidenceScore * 100) | number:'1.0-0' }}%</span>
                  <span *ngIf="confidenceScore === null">Pas encore d'extraction IA</span>
                  <span *ngIf="heuristicExtraction"> · lecture automatique sans IA, à vérifier champ par champ</span>
                </div>
                <div class="ai-desc" *ngIf="facture.doublon_de" style="color: var(--color-danger)">
                  Doublon probable : une autre facture de ce client porte le même fournisseur et le même numéro.
                  <a [routerLink]="['/factures', facture.doublon_de]">Voir la facture d'origine</a>
                </div>
                <div class="ai-desc" *ngIf="facture.statut === StatutFacture.VALIDEE">
                  Facture validée : elle est verrouillée et n'est plus modifiable.
                </div>
                <div class="ai-desc" *ngIf="facture.motif_echec" style="color: var(--color-danger)">
                  {{ facture.motif_echec }}
                </div>
                <div class="ai-desc">
                  {{ isArithmeticValid() ? 'Contrôle arithmétique validé : HT + TVA = TTC.' : 'Écart arithmétique détecté entre HT, TVA et TTC !' }}
                </div>
              </div>
            </div>

            <!-- Risque : pourquoi cette pièce mérite (ou non) une vérification attentive -->
            <section class="risk-panel" *ngIf="facture.risque_niveau && facture.risque_niveau !== 'INCONNU'" aria-labelledby="risk-title">
              <div class="risk-head">
                <h3 id="risk-title" class="risk-title">Points à vérifier</h3>
                <app-risk-badge [niveau]="facture.risque_niveau" [score]="facture.risque_score" [motifs]="facture.risque_motifs || []"></app-risk-badge>
              </div>
              <ul class="risk-list" *ngIf="facture.risque_motifs?.length; else noRisk">
                <li *ngFor="let motif of facture.risque_motifs">{{ motif }}</li>
              </ul>
              <ng-template #noRisk><p class="risk-none">Aucune anomalie détectée sur cette pièce.</p></ng-template>
            </section>

            <!-- Texte lu par l'OCR : permet de comprendre une extraction incomplète -->
            <details class="ocr-text" *ngIf="ocrText">
              <summary>
                Texte lu sur la pièce
                <span class="ocr-conf" *ngIf="ocrConfidence !== null">· lecture {{ (ocrConfidence * 100) | number:'1.0-0' }} %</span>
              </summary>
              <pre>{{ ocrText }}</pre>
            </details>

            <div *ngIf="facture.statut === StatutFacture.REJETEE && facture.motif_rejet" class="reject-reason">
              <strong>Motif du rejet :</strong> {{ facture.motif_rejet }}
            </div>

            <div *ngIf="errorMessage" class="error-banner">{{ errorMessage }}</div>

            <form [formGroup]="form" class="edit-form">
              <!-- Fournisseur Section -->
              <div class="form-section">
                <h3 class="section-title">Fournisseur</h3>
                <div class="form-grid-2">
                  <div class="form-group">
                    <label class="form-label" for="fournisseur">Raison sociale fournisseur</label>
                    <input id="fournisseur" type="text" formControlName="fournisseur" class="form-control" />
                  </div>
                  <div class="form-group">
                    <label class="form-label" for="categorie">Catégorie de charge</label>
                    <input id="categorie" type="text" formControlName="categorie" class="form-control" placeholder="Ex : Carburant" />
                  </div>
                </div>
              </div>

              <!-- Facture Info Section -->
              <div class="form-section">
                <h3 class="section-title">Informations de la pièce</h3>
                <div class="form-grid-3">
                  <div class="form-group">
                    <label class="form-label" for="numero_facture">Numéro de pièce</label>
                    <input id="numero_facture" type="text" formControlName="numero_facture" class="form-control" />
                  </div>
                  <div class="form-group">
                    <label class="form-label" for="date_facture">Date d'émission</label>
                    <input id="date_facture" type="date" formControlName="date_facture" class="form-control" />
                  </div>
                  <div class="form-group">
                    <label class="form-label" for="date_echeance">Date d'échéance</label>
                    <input id="date_echeance" type="date" formControlName="date_echeance" class="form-control" />
                  </div>
                </div>
              </div>

              <!-- Montants Totaux Section -->
              <div class="form-section">
                <h3 class="section-title">Totaux & Taxes</h3>
                <div class="form-grid-4">
                  <div class="form-group">
                    <label class="form-label" for="montant_ht">Total HT</label>
                    <input id="montant_ht" type="number" step="0.01" formControlName="montant_ht" (input)="recalculateTTC()" class="form-control font-semibold" />
                  </div>
                  <div class="form-group">
                    <label class="form-label" for="montant_tva">Montant TVA</label>
                    <input id="montant_tva" type="number" step="0.01" formControlName="montant_tva" (input)="recalculateTTC()" class="form-control font-semibold" />
                  </div>
                  <div class="form-group">
                    <label class="form-label" for="montant_ttc">Total TTC</label>
                    <input id="montant_ttc" type="number" step="0.01" formControlName="montant_ttc" class="form-control font-bold text-primary" />
                  </div>
                  <div class="form-group">
                    <label class="form-label" for="devise">Devise</label>
                    <input id="devise" type="text" maxlength="3" formControlName="devise" class="form-control" />
                  </div>
                </div>
              </div>

              <!-- Lignes de facture -->
              <div class="form-section">
                <div class="section-header-inline">
                  <h3 class="section-title">Détail des lignes ({{ lignes.length }})</h3>
                  <button type="button" class="btn btn-sm btn-secondary" (click)="addLigne()">+ Ajouter une ligne</button>
                </div>

                <div class="ligne-head" *ngIf="lignes.length > 0">
                  <span class="flex-3">Description</span>
                  <span class="flex-1">Qté</span>
                  <span class="flex-1">PU HT</span>
                  <span class="flex-1">TVA %</span>
                  <span class="flex-1">Total TTC</span>
                  <span class="remove-spacer"></span>
                </div>
                <div formArrayName="lignes" class="lignes-list">
                  <div *ngFor="let l of lignes.controls; let i = index" [formGroupName]="i" class="ligne-item">
                    <input type="text" formControlName="description" placeholder="Description article" aria-label="Description" class="form-control flex-3" />
                    <input type="number" formControlName="quantite" placeholder="Qté" aria-label="Quantité" class="form-control flex-1" />
                    <input type="number" step="0.01" formControlName="prix_unitaire_ht" placeholder="PU HT" aria-label="Prix unitaire HT" class="form-control flex-1" />
                    <input type="number" step="0.1" formControlName="taux_tva" placeholder="TVA %" aria-label="Taux de TVA" class="form-control flex-1" />
                    <input type="number" step="0.01" formControlName="montant_ttc" placeholder="Total TTC" aria-label="Total TTC" class="form-control flex-1 font-semibold" />
                    <button type="button" class="btn-remove" (click)="removeLigne(i)" title="Supprimer la ligne" aria-label="Supprimer la ligne">
                      <span class="material-icons-outlined">delete_outline</span>
                    </button>
                  </div>
                </div>
              </div>
            </form>

            <!-- Bottom Actions Bar -->
            <div class="actions-footer">
              <button
                type="button"
                class="btn btn-danger"
                (click)="openRejetDialog()"
                [disabled]="isSaving || facture.statut === StatutFacture.REJETEE || facture.statut === StatutFacture.VALIDEE">
                <span class="material-icons-outlined">cancel</span>
                <span>Rejeter la pièce</span>
              </button>

              <div class="footer-right">
                <button
                  *ngIf="facture.statut === StatutFacture.ECHEC_EXTRACTION"
                  type="button"
                  class="btn btn-secondary"
                  (click)="relancer()"
                  [disabled]="isSaving">
                  <span class="material-icons-outlined">refresh</span>
                  <span>Relancer le traitement</span>
                </button>
                <button
                  type="button"
                  class="btn btn-secondary"
                  (click)="enregistrer()"
                  [disabled]="isSaving || form.pristine || facture.statut === StatutFacture.VALIDEE">
                  <span class="material-icons-outlined">save</span>
                  <span>Enregistrer</span>
                </button>
                <button
                  type="button"
                  class="btn btn-primary"
                  (click)="validerFacture()"
                  [disabled]="isSaving || facture.statut === StatutFacture.VALIDEE">
                  <span class="material-icons-outlined">check_circle</span>
                  <span>{{ isSaving ? 'Enregistrement...' : 'Valider et intégrer' }}</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .validation-container {
      display: flex;
      flex-direction: column;
      gap: 16px;
      height: calc(100vh - 110px);
    }
    .top-nav {
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: var(--color-surface);
      padding: 12px 20px;
      border-radius: var(--radius-md);
      border: 1px solid var(--color-border);
      flex-shrink: 0;
    }
    .nav-left {
      display: flex;
      align-items: center;
      gap: 16px;
    }
    .back-btn {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .piece-title {
      font-size: 1.15rem;
      font-weight: 700;
      margin: 0;
      color: var(--color-text);
    }
    .piece-sub {
      font-size: 0.78rem;
      color: var(--color-text-muted);
      margin: 2px 0 0 0;
    }
    .split-view {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      flex: 1;
      min-height: 0;
    }
    @media (max-width: 1024px) {
      .split-view {
        grid-template-columns: 1fr;
        height: auto;
      }
    }
    .viewer-pane {
      background: var(--color-viewer-toolbar);
      border-radius: var(--radius-md);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      border: 1px solid var(--color-viewer-control);
    }
    .viewer-toolbar {
      height: 48px;
      background: var(--color-viewer-bg);
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 16px;
      border-bottom: 1px solid var(--color-viewer-control);
    }
    .zoom-controls {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .tool-btn {
      background: var(--color-viewer-toolbar);
      border: 1px solid var(--color-viewer-control);
      color: var(--color-viewer-text);
      width: 32px;
      height: 32px;
      border-radius: 6px;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      text-decoration: none;
    }
    .tool-btn:hover {
      background: var(--color-viewer-control);
    }
    .zoom-label {
      color: var(--color-text-muted);
      font-size: 0.8rem;
      min-width: 44px;
      text-align: center;
    }
    .image-viewport {
      flex: 1;
      overflow: auto;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
      background: var(--color-viewer-bg);
    }
    .document-image {
      max-width: 95%;
      max-height: 95%;
      box-shadow: var(--shadow-xl);
      border-radius: 4px;
      transition: transform 0.2s ease-out;
    }
    .form-pane {
      display: flex;
      flex-direction: column;
      min-height: 0;
      overflow-y: auto;
    }
    .form-card {
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      padding: 24px;
      display: flex;
      flex-direction: column;
      gap: 20px;
    }
    .ai-status-card {
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 14px 18px;
      border-radius: 8px;
      border: 1px solid;
    }
    .ai-status-card.valid {
      background: var(--color-success-soft);
      border-color: var(--color-success-border);
      color: var(--color-success-text);
    }
    .ai-status-card.warning {
      background: var(--color-warning-soft);
      border-color: var(--color-warning-border);
      color: var(--color-warning-text);
    }
    .ai-icon span {
      font-size: 26px;
    }
    .ai-title {
      font-weight: 700;
      font-size: 0.92rem;
    }
    .ai-desc {
      font-size: 0.82rem;
      margin-top: 2px;
    }
    .edit-form {
      display: flex;
      flex-direction: column;
      gap: 20px;
    }
    .form-section {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding-bottom: 16px;
      border-bottom: 1px solid var(--color-border);
    }
    .section-title {
      font-size: 0.95rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0;
    }
    .section-header-inline {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .form-grid-2 {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }
    .form-grid-3 {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }
    .form-grid-4 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
      gap: 12px;
    }
    .form-group {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .form-label {
      font-size: 0.78rem;
      font-weight: 600;
      color: var(--color-text-muted);
    }
    .form-control {
      width: 100%;
      min-width: 0;
      height: 38px;
      padding: 0 10px;
      border: 1px solid var(--color-border-strong);
      border-radius: 6px;
      font-size: 0.88rem;
    }
    .font-semibold { font-weight: 600; }
    .font-bold { font-weight: 700; }
    .text-primary { color: var(--color-primary); }
    .lignes-list {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .ligne-item {
      display: flex;
      gap: 8px;
      align-items: center;
    }
    .flex-1 { flex: 1 1 0; min-width: 0; }
    .flex-3 { flex: 3 1 0; min-width: 0; }
    .btn-remove {
      background: none;
      border: none;
      color: var(--color-text-muted);
      cursor: pointer;
      padding: 6px;
    }
    .btn-remove:hover {
      color: var(--color-danger-text);
    }
    .actions-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-top: 12px;
    }
    .btn-danger {
      background-color: var(--color-danger);
      color: white;
      border: none;
      border-radius: 6px;
      padding: 10px 18px;
      font-weight: 600;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .loading-state {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 80px;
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
    .error-state {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
      padding: 80px;
      color: var(--color-danger-text);
    }
    .image-placeholder {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      color: var(--color-text-muted);
      font-size: 0.85rem;
    }
    .image-placeholder .material-icons-outlined {
      font-size: 40px;
    }
    .risk-panel {
      margin-bottom: 16px;
      padding: 14px 16px;
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      background: var(--color-surface);
    }
    .risk-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 8px;
    }
    .risk-title {
      margin: 0;
      font-size: 0.9rem;
      font-weight: 600;
      color: var(--color-text);
    }
    .risk-list {
      margin: 0;
      padding-left: 18px;
      display: grid;
      gap: 4px;
      font-size: 0.85rem;
      color: var(--color-text);
    }
    .risk-none {
      margin: 0;
      font-size: 0.85rem;
      color: var(--color-text-muted);
    }
    .ocr-text {
      margin-bottom: 16px;
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      background: var(--color-surface-muted);
    }
    .ocr-text summary {
      cursor: pointer;
      padding: 10px 14px;
      min-height: 44px;
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--color-text);
    }
    .ocr-text summary:focus-visible {
      outline: none;
      box-shadow: var(--focus-ring);
      border-radius: var(--radius-md);
    }
    .ocr-conf {
      font-weight: 400;
      color: var(--color-text-muted);
    }
    .ocr-text pre {
      margin: 0;
      padding: 0 14px 14px;
      max-height: 280px;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 0.78rem;
      line-height: 1.5;
      color: var(--color-text);
    }
    .reject-reason {
      background: var(--color-danger-soft);
      border: 1px solid var(--color-danger-border);
      color: var(--color-danger-text);
      padding: 10px 14px;
      border-radius: 8px;
      font-size: 0.85rem;
    }
    .error-banner {
      background: var(--color-danger-soft);
      color: var(--color-danger-text);
      padding: 10px 14px;
      border-radius: 8px;
      font-size: 0.85rem;
    }
    .footer-right {
      display: flex;
      gap: 10px;
    }
    .ligne-head {
      display: flex;
      gap: 8px;
      font-size: 0.72rem;
      font-weight: 600;
      color: var(--color-text-muted);
      text-transform: uppercase;
      letter-spacing: 0.02em;
    }
    .remove-spacer {
      width: 36px;
      flex-shrink: 0;
    }
    .btn-remove {
      flex-shrink: 0;
      width: 36px;
    }
    @media (max-width: 640px) {
      .form-grid-2, .form-grid-3, .form-grid-4 {
        grid-template-columns: 1fr 1fr;
      }
      .ligne-item {
        flex-wrap: wrap;
      }
      .ligne-head {
        display: none;
      }
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }
  `]
})
export class FactureValidationComponent implements OnInit, OnDestroy {
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private fb = inject(FormBuilder);
  private facturesService = inject(FacturesService);
  private dialog = inject(MatDialog);

  public StatutFacture = StatutFacture;
  public factureId!: string;
  public facture?: Facture;
  public isLoading = true;
  public isSaving = false;
  public errorMessage: string | null = null;

  public zoomLevel = 100;
  public rotation = 0;
  public imageUrl: string | null = null;
  public imageError = false;
  public confidenceScore: number | null = null;
  public heuristicExtraction = false;
  /** Texte brut lu par l'OCR (PaddleOCR / Tesseract), pour comparer avec les champs extraits */
  public ocrText = '';
  public ocrConfidence: number | null = null;

  public form: FormGroup = this.fb.group({
    fournisseur: [''],
    categorie: [''],
    numero_facture: [''],
    date_facture: [''],
    date_echeance: [''],
    montant_ht: [null],
    montant_tva: [null],
    montant_ttc: [null],
    devise: ['MAD'],
    lignes: this.fb.array([])
  });

  get lignes(): FormArray {
    return this.form.get('lignes') as FormArray;
  }

  ngOnInit(): void {
    this.factureId = this.route.snapshot.paramMap.get('id')!;
    this.loadFacture();
    this.loadImage();
  }

  ngOnDestroy(): void {
    this.releaseImage();
  }

  loadFacture(): void {
    this.isLoading = true;
    this.facturesService.getFactureById(this.factureId).subscribe({
      next: (data) => {
        this.applyFacture(data);
        this.isLoading = false;
      },
      error: (err) => {
        this.isLoading = false;
        this.errorMessage = err.status === 404 ? 'Pièce introuvable.' : 'Impossible de charger cette pièce.';
      }
    });
  }

  /** L'image est protégée par le JWT : téléchargement authentifié puis URL blob locale. */
  private loadImage(): void {
    this.facturesService.getFactureImage(this.factureId).subscribe({
      next: (blob) => {
        this.releaseImage();
        this.imageUrl = URL.createObjectURL(blob);
      },
      error: () => {
        this.imageError = true;
      }
    });
  }

  private releaseImage(): void {
    if (this.imageUrl) {
      URL.revokeObjectURL(this.imageUrl);
      this.imageUrl = null;
    }
  }

  private applyFacture(f: Facture): void {
    this.facture = f;
    const last = f.extractions?.length ? f.extractions[f.extractions.length - 1] : null;
    this.confidenceScore = last ? last.confidence_score : null;
    this.ocrText = last?.raw_text?.trim() || '';
    const ocrConf = last?.donnees_extraites?.['ocr_confidence'];
    this.ocrConfidence = typeof ocrConf === 'number' ? ocrConf : null;
    this.heuristicExtraction = last?.donnees_extraites?.['methode'] === 'heuristique';

    this.form.patchValue({
      fournisseur: f.fournisseur || '',
      categorie: f.categorie || '',
      numero_facture: f.numero_facture || '',
      date_facture: f.date_facture || '',
      date_echeance: f.date_echeance || '',
      montant_ht: f.montant_ht ?? null,
      montant_tva: f.montant_tva ?? null,
      montant_ttc: f.montant_ttc ?? null,
      devise: f.devise || 'EUR'
    });

    this.lignes.clear();
    (f.lignes || []).forEach(l => this.lignes.push(this.buildLigne(l)));
    this.form.markAsPristine();
  }

  private buildLigne(l?: Partial<LigneFacture>): FormGroup {
    return this.fb.group({
      description: [l?.description || ''],
      quantite: [l?.quantite ?? 1],
      prix_unitaire_ht: [l?.prix_unitaire_ht ?? 0],
      taux_tva: [l?.taux_tva ?? 20],
      montant_ttc: [l?.montant_ttc ?? 0]
    });
  }

  addLigne(): void {
    this.lignes.push(this.buildLigne());
    this.form.markAsDirty();
  }

  removeLigne(index: number): void {
    this.lignes.removeAt(index);
    this.form.markAsDirty();
  }

  recalculateTTC(): void {
    const ht = parseFloat(this.form.get('montant_ht')?.value) || 0;
    const tva = parseFloat(this.form.get('montant_tva')?.value) || 0;
    const ttc = Math.round((ht + tva) * 100) / 100;
    this.form.patchValue({ montant_ttc: ttc });
  }

  isArithmeticValid(): boolean {
    const ht = parseFloat(this.form.get('montant_ht')?.value) || 0;
    const tva = parseFloat(this.form.get('montant_tva')?.value) || 0;
    const ttc = parseFloat(this.form.get('montant_ttc')?.value) || 0;
    return Math.abs((ht + tva) - ttc) < 0.05;
  }

  zoomIn(): void {
    if (this.zoomLevel < 250) this.zoomLevel += 25;
  }

  zoomOut(): void {
    if (this.zoomLevel > 50) this.zoomLevel -= 25;
  }

  rotate(): void {
    this.rotation = (this.rotation + 90) % 360;
  }

  resetView(): void {
    this.zoomLevel = 100;
    this.rotation = 0;
  }

  /** Corps de PUT /api/factures/:id (les champs vides deviennent null). */
  private buildCorrection(): FactureCorrectionPayload {
    const v = this.form.value;
    const text = (x: string) => (x && x.trim() ? x.trim() : null);
    const num = (x: unknown) => (x === null || x === '' || x === undefined ? null : Number(x));
    return {
      fournisseur: text(v.fournisseur),
      categorie: text(v.categorie),
      numero_facture: text(v.numero_facture),
      date_facture: v.date_facture || null,
      date_echeance: v.date_echeance || null,
      montant_ht: num(v.montant_ht),
      montant_tva: num(v.montant_tva),
      montant_ttc: num(v.montant_ttc),
      devise: (v.devise || 'EUR').toUpperCase(),
      lignes: (v.lignes as LigneFacture[])
        .filter(l => l.description && l.description.trim())
        .map(l => ({
          description: l.description.trim(),
          quantite: Number(l.quantite) || 1,
          prix_unitaire_ht: Number(l.prix_unitaire_ht) || 0,
          taux_tva: Number(l.taux_tva) || 0,
          montant_ttc: Number(l.montant_ttc) || 0
        }))
    };
  }

  enregistrer(): void {
    this.isSaving = true;
    this.errorMessage = null;
    this.facturesService.corrigerFacture(this.factureId, this.buildCorrection()).subscribe({
      next: (updated) => {
        this.isSaving = false;
        this.applyFacture(updated);
      },
      error: (err) => {
        this.isSaving = false;
        this.errorMessage = err.error?.detail || "L'enregistrement des corrections a échoué.";
      }
    });
  }

  validerFacture(): void {
    this.isSaving = true;
    this.errorMessage = null;

    // Les corrections sont enregistrées avant la validation
    this.facturesService.corrigerFacture(this.factureId, this.buildCorrection()).pipe(
      switchMap(() => this.facturesService.validerFacture(this.factureId, { action: 'VALIDER' }))
    ).subscribe({
      next: () => {
        this.isSaving = false;
        this.router.navigate(['/factures']);
      },
      error: (err) => {
        this.isSaving = false;
        this.errorMessage = err.error?.detail || 'La validation a échoué.';
      }
    });
  }

  relancer(): void {
    this.isSaving = true;
    this.errorMessage = null;
    this.facturesService.relancerFacture(this.factureId).subscribe({
      next: () => {
        this.isSaving = false;
        this.router.navigate(['/factures']);
      },
      error: (err) => {
        this.isSaving = false;
        this.errorMessage = err.error?.detail || 'La relance a échoué.';
      }
    });
  }

  openRejetDialog(): void {
    const dialogRef = this.dialog.open(ConfirmDialogComponent, {
      data: {
        title: 'Rejeter cette pièce',
        message: 'Le client sera informé du rejet et du motif indiqué.',
        confirmText: 'Rejeter la pièce',
        isDestructive: true,
        reasonLabel: 'Motif du rejet',
        reasonDefault: 'Pièce illisible ou non conforme aux exigences comptables.'
      }
    });

    dialogRef.afterClosed().subscribe((motif: string | boolean | undefined) => {
      if (typeof motif !== 'string') return;
      this.isSaving = true;
      this.errorMessage = null;
      this.facturesService.validerFacture(this.factureId, {
        action: 'REJETER',
        motif_rejet: motif || undefined
      }).subscribe({
        next: () => {
          this.isSaving = false;
          this.router.navigate(['/factures']);
        },
        error: (err) => {
          this.isSaving = false;
          this.errorMessage = err.error?.detail || 'Le rejet a échoué.';
        }
      });
    });
  }
}
