import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterModule } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';
import { FacturesService } from '../factures/factures.service';
import { Facture, StatutFacture } from '../../core/models/facture.model';
import { StatusBadgeComponent } from '../../shared/components/status-badge/status-badge.component';
import { EmptyStateComponent } from '../../shared/components/empty-state/empty-state.component';

@Component({
  selector: 'app-client-portal',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule, StatusBadgeComponent, EmptyStateComponent],
  template: `
    <div class="client-portal">
      <!-- Top Navbar -->
      <header class="client-navbar">
        <div class="brand">
          <div class="logo-box">
            <span class="material-icons-outlined">document_scanner</span>
          </div>
          <div>
            <div class="brand-name">ComptaScan</div>
            <div class="brand-sub">Portail Client Entreprise</div>
          </div>
        </div>

        <div class="user-actions">
          <div class="company-badge">
            <span class="material-icons-outlined">storefront</span>
            <span>SAS Boulangerie Saint-Honoré</span>
          </div>
          <button class="logout-btn" (click)="logout()" title="Déconnexion">
            <span class="material-icons-outlined">logout</span>
            <span>Déconnexion</span>
          </button>
        </div>
      </header>

      <!-- Main Container -->
      <main class="main-body">
        <!-- Hero Section with Dropzone -->
        <div class="hero-card">
          <div class="hero-content">
            <h1 class="hero-title">Transmettez vos justificatifs en un clic</h1>
            <p class="hero-sub">
              Déposez vos factures d'achats, reçus et tickets. Notre intelligence artificielle extrait automatiquement les montants, la TVA et le fournisseur pour votre cabinet.
            </p>

            <!-- Upload Box / Drag & Drop -->
            <div 
              class="dropzone" 
              [class.dragging]="isDragging"
              (dragover)="onDragOver($event)"
              (dragleave)="onDragLeave($event)"
              (drop)="onDrop($event)"
              (click)="fileInput.click()">
              <input 
                #fileInput 
                type="file" 
                accept="image/png,image/jpeg,image/webp,application/pdf" 
                style="display: none" 
                (change)="onFileSelected($event)" 
              />
              <div class="drop-icon-circle">
                <span class="material-icons-outlined">cloud_upload</span>
              </div>
              <div class="drop-title">
                {{ isUploading ? 'Téléversement en cours...' : 'Glissez-déposez votre facture ici' }}
              </div>
              <div class="drop-hint">ou cliquez pour sélectionner un fichier (JPG, PNG, PDF jusqu'à 20 Mo)</div>
              <div *ngIf="uploadSuccessMsg" class="upload-badge success">
                <span class="material-icons-outlined">check_circle</span>
                <span>{{ uploadSuccessMsg }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Quick Stats -->
        <div class="stats-row">
          <div class="stat-card">
            <div class="stat-label">Total transmis</div>
            <div class="stat-value">{{ factures.length }}</div>
            <div class="stat-sub">Justificatifs envoyés</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">En cours de traitement</div>
            <div class="stat-value warning">{{ countEnCours }}</div>
            <div class="stat-sub">OCR & contrôle cabinet</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Validées par le cabinet</div>
            <div class="stat-value success">{{ countValidees }}</div>
            <div class="stat-sub">Intégrées en comptabilité</div>
          </div>
        </div>

        <!-- Recent Invoices Table -->
        <div class="history-card">
          <div class="history-header">
            <div>
              <h2 class="history-title">Historique de vos justificatifs</h2>
              <p class="history-sub">Suivez l'état de traitement de vos pièces par votre cabinet comptable</p>
            </div>
            <button class="btn btn-sm btn-secondary" (click)="loadFactures()">
              <span class="material-icons-outlined">refresh</span>
              <span>Actualiser</span>
            </button>
          </div>

          <div *ngIf="isLoading" class="loading-box">
            <div class="spinner"></div>
            <span>Chargement de vos pièces...</span>
          </div>

          <div *ngIf="!isLoading && factures.length === 0">
            <app-empty-state
              icon="receipt_long"
              title="Aucun document pour le moment"
              description="Déposez votre première facture ci-dessus pour lancer le traitement automatique !">
            </app-empty-state>
          </div>

          <div *ngIf="!isLoading && factures.length > 0" class="table-responsive">
            <table class="table">
              <thead>
                <tr>
                  <th>Fichier / Date</th>
                  <th>Fournisseur extrait</th>
                  <th>N° Facture</th>
                  <th>Montant TTC</th>
                  <th>Statut de traitement</th>
                </tr>
              </thead>
              <tbody>
                <tr *ngFor="let f of factures">
                  <td>
                    <div class="file-cell">
                      <span class="material-icons-outlined file-ico">description</span>
                      <div>
                        <div class="file-name">{{ f.filename }}</div>
                        <div class="file-date">{{ f.created_at | date:'dd/MM/yyyy HH:mm' }}</div>
                      </div>
                    </div>
                  </td>
                  <td>
                    <span class="supplier-name">{{ f.fournisseur || 'Analyse en cours...' }}</span>
                  </td>
                  <td>{{ f.numero_facture || '-' }}</td>
                  <td>
                    <span class="amount-ttc">
                      {{ f.montant_ttc ? (f.montant_ttc | currency:(f.devise || 'MAD'):'symbol-narrow':'1.2-2':'fr') : '-' }}
                    </span>
                  </td>
                  <td>
                    <app-status-badge [status]="f.statut"></app-status-badge>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  `,
  styles: [`
    .client-portal {
      min-height: 100vh;
      background-color: var(--color-surface-muted);
      display: flex;
      flex-direction: column;
    }
    .client-navbar {
      background: var(--color-surface);
      height: 70px;
      padding: 0 32px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid var(--color-border);
      box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .logo-box {
      width: 40px;
      height: 40px;
      border-radius: 10px;
      background: var(--color-primary);
      display: flex;
      align-items: center;
      justify-content: center;
      color: white;
      box-shadow: 0 4px 6px -1px rgba(37,99,235,0.3);
    }
    .brand-name {
      font-size: 1.15rem;
      font-weight: 700;
      color: var(--color-text);
    }
    .brand-sub {
      font-size: 0.72rem;
      color: var(--color-text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    .user-actions {
      display: flex;
      align-items: center;
      gap: 16px;
    }
    .company-badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: var(--color-primary-soft);
      color: var(--color-primary);
      padding: 6px 14px;
      border-radius: 20px;
      font-size: 0.85rem;
      font-weight: 600;
    }
    .logout-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: none;
      border: 1px solid var(--color-border);
      border-radius: 8px;
      padding: 6px 12px;
      color: var(--color-text-muted);
      cursor: pointer;
      font-size: 0.85rem;
      transition: all 0.15s;
    }
    .logout-btn:hover {
      background: var(--color-surface-muted);
      color: var(--color-danger-text);
    }
    .main-body {
      flex: 1;
      max-width: 1100px;
      width: 100%;
      margin: 0 auto;
      padding: 32px 24px;
      display: flex;
      flex-direction: column;
      gap: 28px;
    }
    .hero-card {
      background: var(--color-primary);
      border-radius: 16px;
      padding: 36px 32px;
      color: white;
      box-shadow: 0 10px 25px -5px rgba(30, 58, 138, 0.25);
    }
    .hero-title {
      font-size: 1.7rem;
      font-weight: 800;
      margin: 0 0 10px 0;
      letter-spacing: -0.02em;
    }
    .hero-sub {
      font-size: 0.95rem;
      color: var(--color-primary-soft);
      max-width: 720px;
      margin: 0 0 24px 0;
      line-height: 1.6;
    }
    .dropzone {
      background: rgba(255, 255, 255, 0.08);
      border: 2px dashed rgba(255, 255, 255, 0.35);
      border-radius: 12px;
      padding: 32px;
      text-align: center;
      cursor: pointer;
      transition: all 0.2s;
    }
    .dropzone:hover, .dropzone.dragging {
      background: rgba(255, 255, 255, 0.15);
      border-color: var(--color-on-primary);
    }
    .drop-icon-circle {
      width: 52px;
      height: 52px;
      border-radius: 50%;
      background: rgba(255, 255, 255, 0.2);
      margin: 0 auto 12px auto;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .drop-icon-circle span {
      font-size: 28px;
      color: white;
    }
    .drop-title {
      font-size: 1.1rem;
      font-weight: 700;
      color: white;
      margin-bottom: 4px;
    }
    .drop-hint {
      font-size: 0.85rem;
      color: var(--color-text-muted);
    }
    .upload-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      margin-top: 14px;
      padding: 6px 14px;
      border-radius: 20px;
      font-size: 0.85rem;
      font-weight: 600;
    }
    .upload-badge.success {
      background: var(--color-success-text);
      color: var(--color-success-soft);
    }
    .stats-row {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 20px;
    }
    .stat-card {
      background: white;
      border: 1px solid var(--color-border);
      border-radius: 12px;
      padding: 20px 24px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .stat-label {
      font-size: 0.8rem;
      font-weight: 600;
      color: var(--color-text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    .stat-value {
      font-size: 1.8rem;
      font-weight: 800;
      color: var(--color-text);
      margin: 4px 0 2px 0;
    }
    .stat-value.warning { color: var(--color-warning-text); }
    .stat-value.success { color: var(--color-success-text); }
    .stat-sub {
      font-size: 0.75rem;
      color: var(--color-text-muted);
    }
    .history-card {
      background: white;
      border: 1px solid var(--color-border);
      border-radius: 12px;
      overflow: hidden;
      box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .history-header {
      padding: 20px 24px;
      border-bottom: 1px solid var(--color-border);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .history-title {
      font-size: 1.15rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0 0 2px 0;
    }
    .history-sub {
      font-size: 0.82rem;
      color: var(--color-text-muted);
      margin: 0;
    }
    .table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
    }
    .table th {
      background: var(--color-surface-muted);
      padding: 12px 20px;
      font-weight: 600;
      color: var(--color-text-muted);
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      border-bottom: 1px solid var(--color-border);
      text-align: left;
    }
    .table td {
      padding: 16px 20px;
      border-bottom: 1px solid var(--color-border);
      color: var(--color-text);
    }
    .file-cell {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .file-ico {
      color: var(--color-primary);
      font-size: 22px;
    }
    .file-name {
      font-weight: 600;
      color: var(--color-text);
    }
    .file-date {
      font-size: 0.75rem;
      color: var(--color-text-muted);
    }
    .supplier-name {
      font-weight: 500;
    }
    .amount-ttc {
      font-weight: 700;
      color: var(--color-text);
    }
    .loading-box {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      padding: 60px;
      color: var(--color-text-muted);
    }
    .spinner {
      width: 22px;
      height: 22px;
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
export class ClientPortalComponent implements OnInit {
  private authService = inject(AuthService);
  private facturesService = inject(FacturesService);

  public factures: Facture[] = [];
  public isLoading = true;
  public isDragging = false;
  public isUploading = false;
  public uploadSuccessMsg: string | null = null;

  public countEnCours = 0;
  public countValidees = 0;

  ngOnInit(): void {
    this.loadFactures();
  }

  loadFactures(): void {
    this.isLoading = true;
    this.facturesService.getFactures().subscribe({
      next: (list) => {
        this.factures = list as Facture[];
        this.countEnCours = this.factures.filter(
          f => f.statut === StatutFacture.A_VALIDER || f.statut === StatutFacture.RECUE || f.statut === StatutFacture.OCR_EN_COURS
        ).length;
        this.countValidees = this.factures.filter(f => f.statut === StatutFacture.VALIDEE).length;
        this.isLoading = false;
      },
      error: () => {
        this.isLoading = false;
      }
    });
  }

  onDragOver(e: DragEvent): void {
    e.preventDefault();
    this.isDragging = true;
  }

  onDragLeave(e: DragEvent): void {
    e.preventDefault();
    this.isDragging = false;
  }

  onDrop(e: DragEvent): void {
    e.preventDefault();
    this.isDragging = false;
    if (e.dataTransfer && e.dataTransfer.files.length > 0) {
      this.handleFile(e.dataTransfer.files[0]);
    }
  }

  onFileSelected(e: Event): void {
    const input = e.target as HTMLInputElement;
    if (input.files && input.files.length > 0) {
      this.handleFile(input.files[0]);
    }
  }

  handleFile(file: File): void {
    this.isUploading = true;
    this.uploadSuccessMsg = null;

    setTimeout(() => {
      this.isUploading = false;
      this.uploadSuccessMsg = `Pièce "${file.name}" transmise avec succès ! L'analyse OCR est en cours.`;

      const newFacture: Facture = {
        id: 'fac-new-' + Date.now(),
        cabinet_id: 'cab-01',
        client_id: 'cli-01',
        filename: file.name,
        storage_path: 'cab/cli/' + file.name,
        mime_type: file.type || 'image/jpeg',
        statut: StatutFacture.OCR_EN_COURS,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        fournisseur: 'Détection en cours...',
        devise: 'MAD',
        extractions: [],
        lignes: []
      };

      this.factures.unshift(newFacture);
      this.countEnCours++;
    }, 1200);
  }

  logout(): void {
    this.authService.logout();
  }
}

