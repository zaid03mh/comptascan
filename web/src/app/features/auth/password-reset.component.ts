import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AbstractControl, FormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { ActivatedRoute, RouterModule } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';

/**
 * « Mot de passe oublié » en deux écrans, selon la route :
 * - /auth/mot-de-passe-oublie : saisie de l'e-mail, envoi du lien ;
 * - /auth/reinitialiser?token=… : choix du nouveau mot de passe (lien reçu par e-mail).
 */
@Component({
  selector: 'app-password-reset',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  template: `
    <main class="page">
      <div class="card">
        <a routerLink="/auth/login" class="back">
          <span class="material-icons-outlined" aria-hidden="true">arrow_back</span>
          Retour à la connexion
        </a>

        <ng-container *ngIf="mode === 'forgot'; else resetTpl">
          <h1 class="title">Mot de passe oublié</h1>
          <p class="subtitle">Indiquez l'adresse de votre compte : nous vous envoyons un lien pour choisir un nouveau mot de passe.</p>

          <div *ngIf="done" class="banner banner-success" role="status">
            <span class="material-icons-outlined" aria-hidden="true">mark_email_read</span>
            <span>{{ done }}</span>
          </div>

          <form *ngIf="!done" [formGroup]="forgotForm" (ngSubmit)="sendLink()" novalidate>
            <div class="field">
              <label for="email">Adresse e-mail</label>
              <input id="email" type="email" formControlName="email" autocomplete="email" inputmode="email"
                     placeholder="nom@entreprise.ma"
                     [attr.aria-invalid]="invalid(forgotForm.controls.email)"
                     [attr.aria-describedby]="invalid(forgotForm.controls.email) ? 'email-error' : null" />
              <span *ngIf="invalid(forgotForm.controls.email)" id="email-error" class="error">Saisissez une adresse e-mail valide.</span>
            </div>
            <div *ngIf="error" class="banner banner-error" role="alert">{{ error }}</div>
            <button type="submit" class="submit" [disabled]="loading">
              {{ loading ? 'Envoi…' : 'Envoyer le lien' }}
            </button>
          </form>
        </ng-container>

        <ng-template #resetTpl>
          <h1 class="title">Nouveau mot de passe</h1>
          <p class="subtitle">Choisissez un mot de passe d'au moins 8 caractères. Toutes vos sessions ouvertes seront fermées.</p>

          <div *ngIf="!token" class="banner banner-error" role="alert">
            Lien incomplet. Ouvrez le lien reçu par e-mail, ou
            <a routerLink="/auth/mot-de-passe-oublie">demandez-en un nouveau</a>.
          </div>

          <div *ngIf="done" class="banner banner-success" role="status">
            <span class="material-icons-outlined" aria-hidden="true">check_circle</span>
            <span>{{ done }} <a routerLink="/auth/login">Se connecter</a></span>
          </div>

          <form *ngIf="token && !done" [formGroup]="resetForm" (ngSubmit)="saveNewPassword()" novalidate>
            <div class="field">
              <label for="password">Nouveau mot de passe</label>
              <input id="password" type="password" formControlName="password" autocomplete="new-password"
                     [attr.aria-invalid]="invalid(resetForm.controls.password)"
                     aria-describedby="password-help" />
              <span id="password-help" class="help" [class.error]="invalid(resetForm.controls.password)">Au moins 8 caractères.</span>
            </div>
            <div class="field">
              <label for="confirm">Confirmer le mot de passe</label>
              <input id="confirm" type="password" formControlName="confirm" autocomplete="new-password"
                     [attr.aria-invalid]="resetForm.controls.confirm.touched && resetForm.hasError('mismatch')"
                     [attr.aria-describedby]="resetForm.controls.confirm.touched && resetForm.hasError('mismatch') ? 'confirm-error' : null" />
              <span *ngIf="resetForm.controls.confirm.touched && resetForm.hasError('mismatch')" id="confirm-error" class="error">
                Les deux mots de passe ne correspondent pas.
              </span>
            </div>
            <div *ngIf="error" class="banner banner-error" role="alert">
              {{ error }} <a routerLink="/auth/mot-de-passe-oublie">Demander un nouveau lien</a>
            </div>
            <button type="submit" class="submit" [disabled]="loading">
              {{ loading ? 'Enregistrement…' : 'Enregistrer le mot de passe' }}
            </button>
          </form>
        </ng-template>
      </div>
    </main>
  `,
  styles: [`
    .page {
      min-height: 100dvh;
      display: grid;
      place-items: center;
      padding: 24px 16px;
      background: var(--color-bg);
    }
    .card {
      width: 100%;
      max-width: 420px;
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-2xl, 24px);
      padding: 32px 28px;
      box-shadow: var(--shadow-sm);
    }
    .back {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-height: 44px;
      margin: -8px 0 12px -4px;
      padding: 0 4px;
      color: var(--color-text-muted);
      text-decoration: none;
      font-size: 0.875rem;
      border-radius: 8px;
    }
    .back:hover { color: var(--color-text); }
    .back:focus-visible { outline: none; box-shadow: var(--focus-ring); }
    .back .material-icons-outlined { font-size: 18px; }
    .title { margin: 0 0 6px; font-size: 1.5rem; font-weight: 600; color: var(--color-text); letter-spacing: -0.01em; }
    .subtitle { margin: 0 0 24px; font-size: 0.9rem; line-height: 1.5; color: var(--color-text-muted); }
    form { display: grid; gap: 18px; }
    .field { display: grid; gap: 6px; }
    label { font-size: 0.875rem; font-weight: 500; color: var(--color-text); }
    input {
      height: 48px;
      padding: 0 16px;
      border: 1px solid var(--color-border-strong);
      border-radius: var(--radius-pill, 999px);
      background: var(--color-surface-muted);
      font-size: 1rem;
      color: var(--color-text);
    }
    input:focus-visible { outline: none; background: var(--color-surface); box-shadow: var(--focus-ring); }
    input[aria-invalid="true"] { border-color: var(--color-danger); }
    .help { font-size: 0.8rem; color: var(--color-text-muted); }
    .error { font-size: 0.8rem; color: var(--color-danger-text); }
    .submit {
      height: 48px;
      border: none;
      border-radius: var(--radius-pill, 999px);
      background: var(--color-accent-text);
      color: #fff;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      transition: background-color .15s ease;
    }
    .submit:hover:not(:disabled) { background: #9A3412; }
    .submit:focus-visible { outline: none; box-shadow: var(--focus-ring); }
    .submit:disabled { opacity: .6; cursor: progress; }
    .banner {
      display: flex;
      gap: 10px;
      align-items: flex-start;
      padding: 12px 14px;
      border-radius: 12px;
      font-size: 0.875rem;
      line-height: 1.45;
      border: 1px solid transparent;
    }
    .banner .material-icons-outlined { font-size: 20px; }
    .banner a { color: inherit; font-weight: 600; }
    .banner-success { background: var(--color-success-soft); border-color: var(--color-success-border); color: var(--color-success-text); }
    .banner-error { background: var(--color-danger-soft); border-color: var(--color-danger-border); color: var(--color-danger-text); margin-bottom: 4px; }
  `]
})
export class PasswordResetComponent implements OnInit {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private route = inject(ActivatedRoute);

  mode: 'forgot' | 'reset' = 'forgot';
  token = '';
  loading = false;
  done = '';
  error = '';

  forgotForm = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]]
  });

  resetForm = this.fb.nonNullable.group(
    {
      password: ['', [Validators.required, Validators.minLength(8)]],
      confirm: ['', [Validators.required]]
    },
    {
      validators: (group: AbstractControl): ValidationErrors | null =>
        group.get('password')?.value === group.get('confirm')?.value ? null : { mismatch: true }
    }
  );

  ngOnInit(): void {
    this.mode = this.route.snapshot.data['mode'] === 'reset' ? 'reset' : 'forgot';
    this.token = this.route.snapshot.queryParamMap.get('token') ?? '';
  }

  invalid(control: AbstractControl): boolean {
    return control.invalid && (control.touched || control.dirty);
  }

  sendLink(): void {
    if (this.forgotForm.invalid) {
      this.forgotForm.markAllAsTouched();
      return;
    }
    this.loading = true;
    this.error = '';
    this.auth.forgotPassword(this.forgotForm.getRawValue().email.trim()).subscribe({
      next: res => {
        this.loading = false;
        this.done = res.message;
      },
      error: err => {
        this.loading = false;
        this.error = err.status === 429
          ? (err.error?.detail ?? 'Trop de demandes. Réessayez plus tard.')
          : "L'envoi a échoué. Vérifiez votre connexion et réessayez.";
      }
    });
  }

  saveNewPassword(): void {
    if (this.resetForm.invalid) {
      this.resetForm.markAllAsTouched();
      return;
    }
    this.loading = true;
    this.error = '';
    this.auth.resetPassword(this.token, this.resetForm.getRawValue().password).subscribe({
      next: res => {
        this.loading = false;
        this.done = res.message;
      },
      error: err => {
        this.loading = false;
        this.error = err.status === 400
          ? 'Ce lien est invalide, expiré ou a déjà servi.'
          : "L'enregistrement a échoué. Réessayez dans un instant.";
      }
    });
  }
}
