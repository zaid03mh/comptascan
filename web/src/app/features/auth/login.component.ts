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
      <!-- Visuel comptable (décoratif, masqué sur petit écran et aux lecteurs d'écran) -->
      <section class="visual" aria-hidden="true">
        <div class="visual-brand">
          <span class="logo-tile"><span class="material-icons-outlined">document_scanner</span></span>
          <span class="visual-brand-name">ComptaScan</span>
        </div>

        <div class="stage">
          <!-- Total TTC validé -->
          <div class="vcard v-income">
            <div class="v-head">
              <span class="v-chip"><span class="material-icons-outlined">payments</span></span>
              <span class="v-title">Total TTC validé</span>
            </div>
            <div class="v-big">58 728,94 <small>MAD</small></div>
            <div class="v-foot"><span class="v-delta">13,6 % ↗</span><span class="v-muted">depuis le mois dernier</span></div>
          </div>

          <!-- Journal des achats -->
          <div class="vcard v-chart">
            <div class="v-head">
              <span class="v-title">Journal des achats</span>
              <span class="v-dots">···</span>
            </div>
            <div class="v-big">412 300 <small>MAD</small></div>
            <div class="bars">
              <span *ngFor="let b of chartBars" class="bar" [ngClass]="b.tone" [style.height.%]="b.h"></span>
            </div>
            <div class="bar-axis"><span>Oct</span><span>Nov</span><span>Déc</span></div>
            <div class="legend">
              <span><i class="dot d-green"></i>Achats</span>
              <span><i class="dot d-yellow"></i>TVA 20 %</span>
              <span><i class="dot d-orange"></i>Charges</span>
            </div>
          </div>

          <!-- Facture lue par l'OCR -->
          <div class="vcard v-invoice">
            <div class="v-head">
              <span class="v-chip chip-orange"><span class="material-icons-outlined">receipt_long</span></span>
              <span class="v-title">FA-2026-1042</span>
              <span class="v-ocr">Lue à 98 %</span>
            </div>
            <dl class="v-rows">
              <div><dt>Fournisseur</dt><dd>Maroc Telecom</dd></div>
              <div><dt>ICE</dt><dd>001528740000060</dd></div>
              <div><dt>Total HT</dt><dd>1 052,80</dd></div>
              <div><dt>TVA 20 %</dt><dd>210,56</dd></div>
              <div class="total"><dt>Total TTC</dt><dd>1 263,36 MAD</dd></div>
            </dl>
          </div>

          <!-- Pièces lues -->
          <div class="vcard v-read">
            <div class="v-head">
              <span class="v-chip chip-violet"><span class="material-icons-outlined">visibility</span></span>
              <span class="v-title">Pièces lues</span>
            </div>
            <div class="v-big">3 259</div>
            <div class="v-foot"><span class="v-delta">6,22 % ↗</span><span class="v-muted">ce mois-ci</span></div>
          </div>

          <span class="tile tile-a"><span class="material-icons-outlined">calculate</span></span>
          <span class="tile tile-b"><span class="material-icons-outlined">account_balance</span></span>
        </div>

        <div class="visual-caption">
          <h2>La saisie des factures d'achat, sans la saisie.</h2>
          <p>Vos clients photographient, ComptaScan lit, contrôle et prépare l'écriture. Vous validez.</p>
        </div>
      </section>

      <!-- Formulaire -->
      <main class="form-panel">
        <div class="login-card">
          <div class="mobile-brand">
            <span class="logo-tile small"><span class="material-icons-outlined" aria-hidden="true">document_scanner</span></span>
            <span class="brand-name-dark">ComptaScan</span>
          </div>

          <h1 class="title">Se connecter à ComptaScan</h1>
          <p class="subtitle">Accédez à votre espace fiduciaire.</p>

          <div *ngIf="errorMessage" class="error-banner" role="alert">
            <span class="material-icons-outlined" aria-hidden="true">error_outline</span>
            <span>{{ errorMessage }}</span>
          </div>

          <form [formGroup]="loginForm" (ngSubmit)="onSubmit()" class="form" novalidate>
            <div class="form-group">
              <label for="email" class="form-label">Adresse email</label>
              <input
                id="email"
                type="email"
                formControlName="email"
                class="form-control"
                placeholder="nom@cabinet.ma"
                autocomplete="username"
                inputmode="email"
                [attr.aria-invalid]="isFieldInvalid('email')"
                [attr.aria-describedby]="isFieldInvalid('email') ? 'email-error' : null"
                [class.is-invalid]="isFieldInvalid('email')"
              />
              <span *ngIf="isFieldInvalid('email')" id="email-error" class="form-error">
                Veuillez saisir une adresse email valide.
              </span>
            </div>

            <div class="form-group">
              <div class="label-row">
                <label for="password" class="form-label">Mot de passe</label>
                <a routerLink="/auth/mot-de-passe-oublie" class="forgot-link">Mot de passe oublié ?</a>
              </div>
              <div class="input-wrap">
                <input
                  id="password"
                  [type]="showPassword ? 'text' : 'password'"
                  formControlName="password"
                  class="form-control has-action"
                  autocomplete="current-password"
                  [attr.aria-invalid]="isFieldInvalid('password')"
                  [attr.aria-describedby]="isFieldInvalid('password') ? 'password-error' : null"
                  [class.is-invalid]="isFieldInvalid('password')"
                />
                <button type="button" class="reveal-btn" (click)="showPassword = !showPassword"
                        [attr.aria-pressed]="showPassword"
                        [attr.aria-label]="showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'">
                  <span class="material-icons-outlined" aria-hidden="true">{{ showPassword ? 'visibility_off' : 'visibility' }}</span>
                </button>
              </div>
              <span *ngIf="isFieldInvalid('password')" id="password-error" class="form-error">
                Le mot de passe est obligatoire.
              </span>
            </div>

            <button type="submit" class="submit-btn" [disabled]="isLoading">
              <span *ngIf="isLoading" class="spinner" aria-hidden="true"></span>
              <span>{{ isLoading ? 'Connexion en cours…' : 'Se connecter' }}</span>
            </button>
          </form>

          <div class="divider"><span>Première connexion ?</span></div>

          <a routerLink="/auth/activation" class="activation-link">
            <span class="material-icons-outlined" aria-hidden="true">mark_email_read</span>
            Activer un compte avec une invitation
          </a>

          <p class="legal">Espace réservé aux cabinets et à leurs clients.</p>
        </div>
      </main>
    </div>
  `,
  styles: [`
    .login-wrapper {
      min-height: 100vh;
      min-height: 100dvh;
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      background: var(--color-surface);
    }

    /* ── Visuel ───────────────────────────────────────── */
    .visual {
      position: relative;
      overflow: hidden;
      color: #fff;
      background:
        radial-gradient(120% 80% at 10% 0%, #FED7AA 0%, transparent 55%),
        linear-gradient(165deg, #FB923C 0%, #F97316 25%, #DC2626 62%, #7F1D1D 100%);
    }
    .visual::after {
      content: '';
      position: absolute;
      inset: 0;
      pointer-events: none;
      background: linear-gradient(to top, rgb(40 8 0 / 0.78) 0%, rgb(40 8 0 / 0.4) 28%, transparent 55%);
    }
    .visual-brand {
      position: absolute;
      top: var(--space-5);
      left: var(--space-6);
      z-index: 3;
      display: flex;
      align-items: center;
      gap: var(--space-3);
    }
    .logo-tile {
      width: 36px;
      height: 36px;
      border-radius: 11px;
      background: #fff;
      color: var(--color-accent-text);
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .logo-tile.small {
      width: 36px;
      height: 36px;
      background: var(--gradient-primary);
      color: #fff;
    }
    .visual-brand-name {
      font-size: 1.25rem;
      font-weight: 600;
      letter-spacing: -0.02em;
    }

    /* Scène inclinée : cartes flottantes en perspective */
    .stage {
      position: absolute;
      left: 50%;
      top: 42%;
      width: 760px;
      height: 760px;
      margin: -380px 0 0 -380px;
      scale: 0.78;
      transform: perspective(1800px) rotateX(26deg) rotateY(-16deg) rotateZ(14deg);
      transform-origin: 50% 50%;
    }
    @media (min-width: 1500px) { .stage { scale: 0.95; } }
    @media (min-width: 1800px) { .stage { scale: 1.1; } }

    .vcard {
      position: absolute;
      padding: 26px 28px;
      color: var(--color-text);
      background: rgb(255 255 255 / 0.9);
      border: 1px solid rgb(255 255 255 / 0.7);
      border-radius: 30px;
      box-shadow: 0 40px 70px -28px rgb(90 20 0 / 0.55);
    }
    .v-head { display: flex; align-items: center; gap: 12px; }
    .v-title { font-size: 17px; font-weight: 500; color: var(--color-text-muted); flex: 1; }
    .v-dots { color: var(--color-text-subtle); letter-spacing: 2px; font-weight: 700; }
    .v-chip {
      width: 40px;
      height: 40px;
      border-radius: 12px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      background: #DCFCE7;
      color: #15803D;
    }
    .v-chip.chip-orange { background: #FFEDD5; color: #C2410C; }
    .v-chip.chip-violet { background: #EDE9FE; color: #6D28D9; }
    .v-big {
      margin-top: 14px;
      font-size: 46px;
      line-height: 1;
      font-weight: 500;
      letter-spacing: -0.03em;
      font-variant-numeric: tabular-nums;
    }
    .v-big small { font-size: 22px; font-weight: 500; letter-spacing: 0; color: var(--color-text-muted); }
    .v-foot { margin-top: 16px; display: flex; align-items: center; gap: 12px; }
    .v-delta {
      padding: 6px 12px;
      border-radius: 10px;
      background: #DCFCE7;
      color: #166534;
      font-size: 15px;
      font-weight: 600;
    }
    .v-muted { font-size: 15px; color: var(--color-text-subtle); }

    .v-income { left: 330px; top: 24px; width: 400px; }
    .v-read { left: 42px; top: 540px; width: 330px; }
    .v-chart { left: -48px; top: 134px; width: 410px; }
    .v-invoice { left: 392px; top: 262px; width: 360px; }

    .bars {
      margin-top: 20px;
      height: 150px;
      display: flex;
      align-items: flex-end;
      gap: 10px;
    }
    .bar { flex: 1; border-radius: 14px; }
    .bar.g { background: #10B981; }
    .bar.gs { background: #D1FAE5; }
    .bar.y { background: #FCD34D; }
    .bar.ys { background: #FEF3C7; }
    .bar.o { background: #EA580C; }
    .bar.os { background: #FFEDD5; }
    .bar-axis {
      display: flex;
      justify-content: space-around;
      margin-top: 8px;
      font-size: 14px;
      color: var(--color-text-subtle);
    }
    .legend { display: flex; gap: 18px; margin-top: 14px; font-size: 14px; color: var(--color-text-muted); }
    .legend span { display: inline-flex; align-items: center; gap: 7px; }
    .dot { width: 12px; height: 12px; border-radius: 4px; display: inline-block; }
    .d-green { background: #10B981; }
    .d-yellow { background: #FCD34D; }
    .d-orange { background: #EA580C; }

    .v-ocr {
      padding: 5px 11px;
      border-radius: 10px;
      background: #DCFCE7;
      color: #166534;
      font-size: 14px;
      font-weight: 600;
    }
    .v-rows { margin: 16px 0 0; display: flex; flex-direction: column; gap: 10px; }
    .v-rows div { display: flex; justify-content: space-between; gap: 16px; font-size: 16px; }
    .v-rows dt { color: var(--color-text-subtle); }
    .v-rows dd { margin: 0; font-weight: 500; font-variant-numeric: tabular-nums; }
    .v-rows .total {
      margin-top: 6px;
      padding-top: 12px;
      border-top: 1px dashed var(--color-border-strong);
      font-weight: 600;
    }
    .v-rows .total dt { color: var(--color-text); }

    /* Pastilles d'icônes posées sur les cartes */
    .tile {
      position: absolute;
      width: 118px;
      height: 118px;
      border-radius: 32px;
      background: #fff;
      color: var(--color-accent-text);
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 34px 56px -22px rgb(90 20 0 / 0.6);
    }
    .tile .material-icons-outlined { font-size: 62px; }
    .tile-a { left: 560px; top: 150px; }
    .tile-b { left: 292px; top: 600px; color: #15803D; }

    .visual-caption {
      position: absolute;
      left: var(--space-6);
      right: var(--space-6);
      bottom: var(--space-6);
      z-index: 3;
      max-width: 520px;
    }
    .visual-caption h2 {
      margin: 0 0 var(--space-2);
      font-size: clamp(1.5rem, 2.2vw, 2rem);
      font-weight: 600;
      line-height: 1.2;
    }
    .visual-caption p {
      margin: 0;
      font-size: 1rem;
      color: rgb(255 255 255 / 0.86);
    }

    /* ── Formulaire ───────────────────────────────────── */
    .form-panel {
      display: flex;
      align-items: center;
      justify-content: center;
      padding: var(--space-6) var(--space-5);
    }
    .login-card {
      width: 100%;
      max-width: 400px;
      animation: page-enter var(--dur-slow) var(--ease-out) both;
    }
    .mobile-brand {
      display: none;
      align-items: center;
      justify-content: center;
      gap: var(--space-3);
      margin-bottom: var(--space-6);
    }
    .brand-name-dark { font-size: 1.25rem; font-weight: 600; letter-spacing: -0.02em; }
    .title {
      margin: 0;
      text-align: center;
      font-size: 1.75rem;
      font-weight: 600;
      letter-spacing: -0.02em;
    }
    .subtitle {
      margin: var(--space-2) 0 var(--space-6);
      text-align: center;
      color: var(--color-text-muted);
    }
    .form { display: flex; flex-direction: column; gap: var(--space-4); }
    .form-group { display: flex; flex-direction: column; gap: 6px; }
    .form-label { font-size: 0.875rem; font-weight: 500; color: var(--color-text); padding-left: var(--space-2); }
    .label-row { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2); }
    .forgot-link {
      display: inline-flex; align-items: center; min-height: 32px; padding: 0 var(--space-2);
      font-size: 0.8125rem; font-weight: 500; color: var(--color-accent-text); text-decoration: none; border-radius: 8px;
    }
    .forgot-link:hover { text-decoration: underline; }
    .forgot-link:focus-visible { outline: none; box-shadow: var(--focus-ring); }

    /* Champs « pilule » grisés */
    .form-control {
      width: 100%;
      height: 52px;
      padding: 0 var(--space-5);
      border: 1px solid transparent;
      border-radius: var(--radius-pill);
      background: var(--color-surface-sunken);
      font-size: 1rem;
    }
    .form-control.has-action { padding-right: 52px; }
    .form-control.is-invalid {
      background: var(--color-danger-soft);
      border-color: var(--color-danger);
    }
    .input-wrap { position: relative; }
    .reveal-btn {
      position: absolute;
      right: 6px;
      top: 50%;
      transform: translateY(-50%);
      width: 40px;
      height: 40px;
      border: none;
      border-radius: 50%;
      background: transparent;
      color: var(--color-text-muted);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .reveal-btn:hover { background: var(--color-surface); color: var(--color-text); }
    .form-error { font-size: 0.8125rem; color: var(--color-danger-text); padding-left: var(--space-2); }

    /* Bouton orange (blanc sur #C2410C : 5,2:1) */
    .submit-btn {
      margin-top: var(--space-2);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: var(--space-2);
      height: 52px;
      border: none;
      border-radius: var(--radius-pill);
      background: var(--color-accent-text);
      color: #fff;
      font-family: inherit;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: background-color var(--dur-fast) ease, transform var(--dur-fast) ease, box-shadow var(--dur-base) var(--ease-out);
    }
    .submit-btn:hover:not(:disabled) { background: #9A3412; box-shadow: 0 10px 24px -10px rgb(194 65 12 / 0.7); }
    .submit-btn:active:not(:disabled) { transform: scale(0.99); }
    .submit-btn:disabled { opacity: 0.65; cursor: not-allowed; }
    .spinner {
      width: 18px;
      height: 18px;
      border-radius: 50%;
      border: 2px solid rgb(255 255 255 / 0.4);
      border-top-color: #fff;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .divider {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      margin: var(--space-5) 0 var(--space-4);
      color: var(--color-text-subtle);
      font-size: 0.875rem;
    }
    .divider::before, .divider::after { content: ''; flex: 1; height: 1px; background: var(--color-border); }
    .activation-link {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: var(--space-2);
      height: 52px;
      border: 1px solid var(--color-border-strong);
      border-radius: var(--radius-pill);
      color: var(--color-text);
      text-decoration: none;
      font-weight: 500;
      transition: background-color var(--dur-fast) ease, border-color var(--dur-fast) ease;
    }
    .activation-link:hover { background: var(--color-surface-muted); border-color: var(--color-text-subtle); }
    .activation-link .material-icons-outlined { font-size: 20px; }
    .legal {
      margin: var(--space-6) 0 0;
      text-align: center;
      font-size: 0.8125rem;
      color: var(--color-text-subtle);
    }

    @media (max-width: 959px) {
      .login-wrapper { grid-template-columns: minmax(0, 1fr); background: var(--color-bg); }
      .visual { display: none; }
      .mobile-brand { display: flex; }
      .form-panel { align-items: flex-start; padding-top: var(--space-7); }
    }
  `]
})
export class LoginComponent {
  private fb = inject(FormBuilder);
  private authService = inject(AuthService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);

  /** Colonnes décoratives du graphique du visuel (hauteur en %, teinte). */
  public readonly chartBars = [
    { h: 40, tone: 'os' }, { h: 62, tone: 'o' }, { h: 34, tone: 'gs' }, { h: 78, tone: 'g' },
    { h: 52, tone: 'ys' }, { h: 66, tone: 'y' }, { h: 30, tone: 'os' }, { h: 54, tone: 'o' },
  ];

  public loginForm: FormGroup = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required]]
  });

  public isLoading = false;
  public showPassword = false;
  public errorMessage: string | null = null;

  isFieldInvalid(name: string): boolean {
    const control = this.loginForm.get(name);
    return !!(control && control.invalid && (control.dirty || control.touched));
  }

  onSubmit(): void {
    if (this.loginForm.invalid) {
      // Affiche les erreurs sous chaque champ plutôt que de bloquer en silence.
      this.loginForm.markAllAsTouched();
      return;
    }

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
        } else if (err.status === 429) {
          this.errorMessage = 'Trop de tentatives de connexion. Patientez quelques minutes avant de réessayer.';
        } else if (err.status === 0) {
          this.errorMessage = 'Serveur injoignable. Vérifiez votre connexion internet.';
        } else {
          this.errorMessage = 'Une erreur est survenue lors de la connexion. Veuillez réessayer.';
        }
      }
    });
  }
}
