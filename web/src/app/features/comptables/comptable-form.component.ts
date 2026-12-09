import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { switchMap } from 'rxjs';
import { ApiService } from '../../core/services/api.service';
import { Comptable, InvitationResponse } from '../../core/models/cabinet.model';
import { Role } from '../../core/models/user.model';

@Component({
  selector: 'app-comptable-form',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, MatDialogModule],
  template: `
    <div class="comptable-modal">
      <div class="modal-header">
        <h2 class="modal-title">Nouveau comptable</h2>
        <p class="modal-sub">Créez le compte collaborateur et générez son lien d'activation</p>
      </div>

      <div *ngIf="errorMessage" class="error-banner">
        <span class="material-icons-outlined">error_outline</span>
        <span>{{ errorMessage }}</span>
      </div>

      <div *ngIf="activationLink" class="success-banner">
        <p class="success-title">Compte créé. Transmettez ce lien d'activation au collaborateur :</p>
        <input class="form-control" [value]="activationLink" readonly (focus)="$any($event.target).select()" />
        <div class="modal-actions">
          <button type="button" class="btn btn-secondary" (click)="copyLink()">{{ copied ? 'Copié' : 'Copier le lien' }}</button>
          <button type="button" class="btn btn-primary" (click)="onDone()">Terminer</button>
        </div>
      </div>

      <form *ngIf="!activationLink" [formGroup]="form" (ngSubmit)="onSubmit()" class="form">
        <div class="form-group">
          <label class="form-label" for="prenom">Prénom *</label>
          <input id="prenom" type="text" formControlName="prenom" class="form-control" placeholder="Jean" />
        </div>

        <div class="form-group">
          <label class="form-label" for="nom">Nom *</label>
          <input id="nom" type="text" formControlName="nom" class="form-control" placeholder="Dupont" />
        </div>

        <div class="form-group">
          <label class="form-label" for="email">Email professionnel *</label>
          <input id="email" type="email" formControlName="email" class="form-control" placeholder="j.dupont@cabinet.fr" />
        </div>

        <div class="form-group">
          <label class="form-label" for="role">Rôle au sein du cabinet *</label>
          <select id="role" formControlName="role" class="form-control">
            <option [value]="Role.COMPTABLE">Collaborateur comptable</option>
            <option [value]="Role.ADMIN_CABINET">Expert-comptable / Administrateur</option>
          </select>
        </div>

        <div class="modal-actions">
          <button type="button" class="btn btn-secondary" (click)="onCancel()">Annuler</button>
          <button type="submit" class="btn btn-primary" [disabled]="form.invalid || isLoading">
            {{ isLoading ? 'Envoi...' : "Envoyer l'invitation" }}
          </button>
        </div>
      </form>
    </div>
  `,
  styles: [`
    .comptable-modal {
      padding: 24px;
      max-width: 480px;
    }
    .modal-header {
      margin-bottom: 20px;
    }
    .modal-title {
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0 0 4px 0;
    }
    .modal-sub {
      font-size: 0.85rem;
      color: var(--color-text-muted);
      margin: 0;
    }
    .form {
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .form-group {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .form-label {
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--color-text);
    }
    .form-control {
      height: 42px;
      padding: 0 12px;
      border: 1px solid var(--color-border-strong);
      border-radius: 6px;
      font-size: 0.9rem;
      background: var(--color-surface);
      color: var(--color-text);
    }
    .form-control:focus {
      outline: none;
      border-color: var(--color-primary);
    }
    select.form-control {
      appearance: auto;
      cursor: pointer;
    }
    .modal-actions {
      display: flex;
      justify-content: flex-end;
      gap: 12px;
      margin-top: 12px;
    }
    .success-banner {
      background-color: var(--color-success-soft);
      border: 1px solid var(--color-success-border);
      color: var(--color-success-text);
      padding: 14px;
      border-radius: 8px;
      font-size: 0.85rem;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .success-title {
      margin: 0;
      font-weight: 600;
    }
    .error-banner {
      background-color: var(--color-danger-soft);
      color: var(--color-danger-text);
      padding: 10px 12px;
      border-radius: 6px;
      font-size: 0.85rem;
      margin-bottom: 14px;
      display: flex;
      gap: 8px;
      align-items: center;
    }
  `]
})
export class ComptableFormComponent {
  private fb = inject(FormBuilder);
  private api = inject(ApiService);
  private dialogRef = inject(MatDialogRef<ComptableFormComponent>);

  public Role = Role;
  public form: FormGroup = this.fb.group({
    prenom: ['', Validators.required],
    nom: ['', Validators.required],
    email: ['', [Validators.required, Validators.email]],
    role: [Role.COMPTABLE, Validators.required]
  });

  public isLoading = false;
  public errorMessage: string | null = null;
  public activationLink: string | null = null;
  public copied = false;
  private created: Comptable | null = null;

  onCancel(): void {
    this.dialogRef.close(this.created);
  }

  onDone(): void {
    this.dialogRef.close(this.created);
  }

  copyLink(): void {
    if (this.activationLink && navigator.clipboard) {
      navigator.clipboard.writeText(this.activationLink).then(() => (this.copied = true));
    }
  }

  onSubmit(): void {
    if (this.form.invalid) return;

    this.isLoading = true;
    this.errorMessage = null;
    this.activationLink = null;

    const { prenom, nom, email, role } = this.form.value;
    let invitation: InvitationResponse;

    // 1. Création du compte (invitation) dans auth-service, 2. fiche collaborateur dans cabinet-service
    this.api.post<InvitationResponse>('/api/auth/invite', { email, role, nom, prenom }).pipe(
      switchMap(inv => {
        invitation = inv;
        return this.api.post<Comptable>('/api/comptables', { user_id: inv.user_id, email, nom, prenom, role });
      })
    ).subscribe({
      next: (created) => {
        this.isLoading = false;
        this.created = created;
        this.activationLink = `${window.location.origin}/auth/activation?token=${encodeURIComponent(invitation.token)}`;
      },
      error: (err) => {
        this.isLoading = false;
        this.errorMessage = err.error?.detail || 'Erreur lors de l\'envoi de l\'invitation.';
      }
    });
  }
}
