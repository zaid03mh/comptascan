import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterModule, ActivatedRoute } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';
import { Role } from '../../core/models/user.model';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  template: `
    <div class="login-wrapper">
      <div class="login-card">
        <div class="brand-header">
          <div class="logo-box">
            <span class="material-icons-outlined">document_scanner</span>
          </div>
          <h2 class="title">ComptaScan</h2>
          <p class="subtitle">Connexion à votre espace fiduciaire</p>
        </div>

        <div *ngIf="errorMessage" class="error-banner">
          <span class="material-icons-outlined">error_outline</span>
          <span>{{ errorMessage }}</span>
        </div>

        <form [formGroup]="loginForm" (ngSubmit)="onSubmit()" class="form">
          <div class="form-group">
            <label for="email" class="form-label">Adresse email professionnelle</label>
            <input
              id="email"
              type="email"
              formControlName="email"
              class="form-control"
              placeholder="comptable@cabinet.fr"
              [class.is-invalid]="isFieldInvalid('email')"
            />
            <span *ngIf="isFieldInvalid('email')" class="form-error">
              Veuillez saisir une adresse email valide
            </span>
          </div>

          <div class="form-group">
            <label for="password" class="form-label">Mot de passe</label>
            <input
              id="password"
              type="password"
              formControlName="password"
              class="form-control"
              placeholder="••••••••••••"
              [class.is-invalid]="isFieldInvalid('password')"
            />
            <span *ngIf="isFieldInvalid('password')" class="form-error">
              Le mot de passe est obligatoire
            </span>
          </div>

          <button
            type="submit"
            class="btn btn-primary submit-btn"
            [disabled]="loginForm.invalid || isLoading">
            <span *ngIf="isLoading" class="spinner"></span>
            <span>{{ isLoading ? 'Connexion en cours...' : 'Se connecter' }}</span>
          </button>
        </form>

        <div class="footer-links">
          <a routerLink="/auth/activation" class="link">Activer un compte avec une invitation</a>
        </div>
      </div>
    </div>
  `,
  styles: [`
    .login-wrapper {
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      background: var(--color-bg);
      padding: 24px;
    }
    .login-card {
      width: 100%;
      max-width: 440px;
      background: var(--color-surface);
      border-radius: var(--radius-lg);
      padding: 40px;
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.25);
    }
    .brand-header {
      text-align: center;
      margin-bottom: 28px;
    }
    .logo-box {
      width: 52px;
      height: 52px;
      background: var(--color-primary);
      border-radius: 12px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: white;
      margin-bottom: 12px;
      box-shadow: 0 8px 16px -2px rgba(37, 99, 235, 0.4);
    }
    .logo-box span {
      font-size: 28px;
    }
    .title {
      font-size: 1.5rem;
      font-weight: 700;
      color: var(--color-text);
      margin: 0 0 6px 0;
    }
    .subtitle {
      font-size: 0.9rem;
      color: var(--color-text-muted);
      margin: 0;
    }
    .error-banner {
      background-color: var(--color-danger-soft);
      border: 1px solid var(--color-danger-border);
      color: var(--color-danger-text);
      padding: 12px 14px;
      border-radius: 8px;
      font-size: 0.85rem;
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 20px;
    }
    .form {
      display: flex;
      flex-direction: column;
      gap: 20px;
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
      transition: all 0.15s;
    }
    .form-control:focus {
      outline: none;
      border-color: var(--color-primary);
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.15);
    }
    .form-control.is-invalid {
      border-color: var(--color-danger);
    }
    .form-error {
      font-size: 0.78rem;
      color: var(--color-danger-text);
    }
    .submit-btn {
      height: 46px;
      margin-top: 6px;
      font-size: 0.95rem;
      font-weight: 600;
      background-color: var(--color-primary);
      color: white;
      border: none;
      border-radius: 8px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      transition: background 0.15s;
    }
    .submit-btn:hover:not(:disabled) {
      background-color: var(--color-primary);
    }
    .submit-btn:disabled {
      opacity: 0.65;
      cursor: not-allowed;
    }
    .footer-links {
      margin-top: 24px;
      text-align: center;
      font-size: 0.85rem;
    }
    .link {
      color: var(--color-primary);
      text-decoration: none;
      font-weight: 500;
    }
    .link:hover {
      text-decoration: underline;
    }
    .spinner {
      width: 16px;
      height: 16px;
      border: 2px solid var(--color-on-primary);
      border-top-color: transparent;
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }
  `]
})
export class LoginComponent {
  private fb = inject(FormBuilder);
  private authService = inject(AuthService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);

  public loginForm: FormGroup = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required]]
  });

  public isLoading = false;
  public errorMessage: string | null = null;

  isFieldInvalid(name: string): boolean {
    const control = this.loginForm.get(name);
    return !!(control && control.invalid && (control.dirty || control.touched));
  }

  onSubmit(): void {
    if (this.loginForm.invalid) return;

    this.isLoading = true;
    this.errorMessage = null;

    const { email, password } = this.loginForm.value;

    this.authService.login(email, password).subscribe({
      next: (res) => {
        this.isLoading = false;
        if (res.role === Role.CLIENT) {
          this.router.navigateByUrl('/client');
          return;
        }
        const returnUrl = this.route.snapshot.queryParams['returnUrl'] || '/dashboard';
        this.router.navigateByUrl(returnUrl);
      },
      error: (err) => {
        this.isLoading = false;
        if (err.status === 401) {
          this.errorMessage = 'Identifiants invalides. Vérifiez votre email et mot de passe.';
        } else if (err.status === 403) {
          this.errorMessage = err.error?.detail || 'Votre compte est suspendu ou révoqué.';
        } else if (err.status === 0) {
          this.errorMessage = 'Serveur injoignable. Vérifiez que les services sont démarrés.';
        } else {
          this.errorMessage = 'Une erreur est survenue lors de la connexion. Veuillez réessayer.';
        }
      }
    });
  }
}

