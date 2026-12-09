import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { ClientsService } from './clients.service';
import { Client, ClientCreatePayload } from '../../core/models/client.model';

@Component({
  selector: 'app-client-form',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, MatDialogModule],
  template: `
    <div class="client-modal">
      <div class="modal-header">
        <h2 class="modal-title">Nouveau client dossier</h2>
        <p class="modal-sub">Créez l'accès entreprise et déclenchez l'invitation mobile</p>
      </div>

      <div *ngIf="errorMessage" class="error-banner">
        <span>{{ errorMessage }}</span>
      </div>

      <div *ngIf="activationLink" class="success-banner">
        <p class="success-title">Dossier créé. Transmettez ce lien d'activation au client :</p>
        <input class="form-control" [value]="activationLink" readonly (focus)="$any($event.target).select()" />
        <div class="modal-actions">
          <button type="button" class="btn btn-secondary" (click)="copyLink()">{{ copied ? 'Copié' : 'Copier le lien' }}</button>
          <button type="button" class="btn btn-primary" (click)="onDone()">Terminer</button>
        </div>
      </div>

      <form *ngIf="!activationLink" [formGroup]="clientForm" (ngSubmit)="onSubmit()" class="form">
        <div class="form-group">
          <label class="form-label" for="nom">Dénomination sociale *</label>
          <input
            id="nom"
            type="text"
            formControlName="nom"
            class="form-control"
            placeholder="Ex: SAS Boulangerie Saint-Honoré"
          />
        </div>

        <div class="form-group">
          <label class="form-label" for="siren">Numéro SIREN (9 chiffres)</label>
          <input
            id="siren"
            type="text"
            formControlName="siren"
            class="form-control"
            placeholder="Ex: 847921004"
            maxlength="9"
          />
        </div>

        <div class="form-group">
          <label class="form-label" for="email_contact">Email du dirigeant (pour invitation) *</label>
          <input
            id="email_contact"
            type="email"
            formControlName="email_contact"
            class="form-control"
            placeholder="dirigeant@societe.fr"
          />
        </div>

        <div class="form-group">
          <label class="form-label" for="telephone">Numéro de téléphone</label>
          <input
            id="telephone"
            type="tel"
            formControlName="telephone"
            class="form-control"
            placeholder="+33 6 12 34 56 78"
          />
        </div>

        <div class="modal-actions">
          <button type="button" class="btn btn-secondary" (click)="onCancel()">Annuler</button>
          <button type="submit" class="btn btn-primary" [disabled]="clientForm.invalid || isLoading">
            {{ isLoading ? 'Création...' : 'Créer et inviter' }}
          </button>
        </div>
      </form>
    </div>
  `,
  styles: [`
    .client-modal {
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
    }
    .form-control:focus {
      outline: none;
      border-color: var(--color-primary);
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
      padding: 10px;
      border-radius: 6px;
      font-size: 0.85rem;
      margin-bottom: 14px;
    }
  `]
})
export class ClientFormComponent {
  private fb = inject(FormBuilder);
  private clientsService = inject(ClientsService);
  private dialogRef = inject(MatDialogRef<ClientFormComponent>);

  public clientForm: FormGroup = this.fb.group({
    nom: ['', [Validators.required]],
    siren: ['', [Validators.pattern(/^\d{9}$/)]],
    email_contact: ['', [Validators.required, Validators.email]],
    telephone: ['']
  });

  public isLoading = false;
  public errorMessage: string | null = null;
  public activationLink: string | null = null;
  public copied = false;
  private created: Client | null = null;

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
    if (this.clientForm.invalid) return;

    this.isLoading = true;
    this.errorMessage = null;

    const raw = this.clientForm.value;
    const payload: ClientCreatePayload = {
      nom: raw.nom.trim(),
      email_contact: raw.email_contact.trim(),
      siren: raw.siren || null,
      telephone: raw.telephone || null
    };

    this.clientsService.createClientWithInvitation(payload).subscribe({
      next: ({ client, invitation }) => {
        this.isLoading = false;
        this.created = client;
        this.activationLink = `${window.location.origin}/auth/activation?token=${encodeURIComponent(invitation.token)}`;
      },
      error: (err) => {
        this.isLoading = false;
        this.errorMessage = err.error?.detail || 'Erreur lors de la création du client.';
      }
    });
  }
}

