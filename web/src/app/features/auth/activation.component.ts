import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';

@Component({
  selector: 'app-activation',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  template: `
    <div class="activation-wrapper">
      <div class="card">
        <div class="brand-header">
          <div class="logo-box">
            <span class="material-icons-outlined">verified_user</span>
          </div>
          <h2 class="title">Activation du compte</h2>
          <p class="subtitle">Définissez votre mot de passe pour accéder à ComptaScan</p>
        </div>

        <div *ngIf="successMessage" class="success-banner">
          <span class="material-icons-outlined">check_circle</span>
          <div>
            <p style="margin: 0 0 8px 0; font-weight: 600;">{{ successMessage }}</p>
            <a routerLink="/auth/login" class="btn btn-sm btn-primary" style="display: inline-block;">Se connecter</a>
          </div>
        </div>

        <div *ngIf="errorMessage" class="error-banner">
          <span class="material-icons-outlined">error_outline</span>
          <span>{{ errorMessage }}</span>
        </div>

        <form *ngIf="!successMessage" [formGroup]="form" (ngSubmit)="onSubmit()" class="form">
          <div class="form-group">
            <label for="token" class="form-label">Jeton d'invitation (Token)</label>
            <input
              id="token"
              type="text"
              formControlName="token"
              class="form-control"
              placeholder="Collez votre code d'invitation"
            />
          </div>

          <div class="form-group">
            <label for="password" class="form-label">Nouveau mot de passe</label>
            <input
              id="password"
              type="password"
              formControlName="password"
              class="form-control"
              placeholder="Minimum 8 caractères"
            />
          </div>

          <button
            type="submit"
            class="btn btn-primary submit-btn"
            [disabled]="form.invalid || isLoading">
            <span>{{ isLoading ? 'Activation...' : 'Activer mon compte' }}</span>
          </button>
        </form>

        <div class="footer-links">
          <a routerLink="/auth/login" class="link">Retour à la connexion</a>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .activation-wrapper {
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      background: var(--color-bg);
      padding: 24px;
    }
    .card {
      width: 100%;
      max-width: 440px;
      background: var(--color-surface);
      border-radius: var(--radius-lg);
      padding: 40px;
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.25);
    }
    .brand-header {
      text-align: center;
      margin-bottom: 24px;
    }
    .logo-box {
      width: 52px;
      height: 52px;
      background: var(--color-success);
      border-radius: 12px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: white;
      margin-bottom: 12px;
    }
    .title {
      font-size: 1.4rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0 0 6px 0;
    }
    .subtitle {
      font-size: 0.88rem;
      color: var(--color-text-muted);
      margin: 0;
    }
    .form {
      display: flex;
      flex-direction: column;
      gap: 18px;
    }
    .form-group {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .form-label {
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--color-text);
    }
    .form-control {
      height: 44px;
      padding: 0 14px;
      border: 1px solid var(--color-border-strong);
      border-radius: 8px;
      font-size: 0.95rem;
    }
    .submit-btn {
      height: 46px;
      margin-top: 6px;
      font-size: 0.95rem;
      font-weight: 600;
      background-color: var(--color-success);
      color: white;
      border: none;
      border-radius: 8px;
      cursor: pointer;
    }
    .submit-btn:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
    .error-banner {
      background-color: var(--color-danger-soft);
      border: 1px solid var(--color-danger-border);
      color: var(--color-danger-text);
      padding: 12px;
      border-radius: 8px;
      margin-bottom: 16px;
      display: flex;
      gap: 8px;
      font-size: 0.85rem;
    }
    .success-banner {
      background-color: var(--color-success-soft);
      border: 1px solid var(--color-success-border);
      color: var(--color-success-text);
      padding: 16px;
      border-radius: 8px;
      display: flex;
      gap: 12px;
      font-size: 0.9rem;
    }
    .footer-links {
      margin-top: 24px;
      text-align: center;
      font-size: 0.85rem;
    }
    .link {
      color: var(--color-primary);
      text-decoration: none;
    }
  `]
})
export class ActivationComponent implements OnInit {
  private fb = inject(FormBuilder);
  private authService = inject(AuthService);
  private route = inject(ActivatedRoute);

  public form: FormGroup = this.fb.group({
    token: ['', [Validators.required]],
    password: ['', [Validators.required, Validators.minLength(8)]]
  });

  public isLoading = false;
  public errorMessage: string | null = null;
  public successMessage: string | null = null;

  ngOnInit(): void {
    const tokenParam = this.route.snapshot.queryParams['token'];
    if (tokenParam) {
      this.form.patchValue({ token: tokenParam });
    }
  }

  onSubmit(): void {
    if (this.form.invalid) return;

    this.isLoading = true;
    this.errorMessage = null;

    const { token, password } = this.form.value;

    this.authService.activateAccount(token, password).subscribe({
      next: () => {
        this.isLoading = false;
        this.successMessage = 'Votre compte a été activé avec succès ! Vous pouvez maintenant vous connecter.';
      },
      error: (err) => {
        this.isLoading = false;
        this.errorMessage = err.error?.detail || "Jeton d'invitation invalide ou expiré.";
      }
    });
  }
}

