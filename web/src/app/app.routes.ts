import { Routes } from '@angular/router';
import { authGuard } from './core/auth/auth.guard';
import { roleGuard } from './core/auth/role.guard';
import { Role } from './core/models/user.model';
import { ShellComponent } from './layout/shell.component';

export const routes: Routes = [
  {
    path: 'auth/login',
    loadComponent: () => import('./features/auth/login.component').then(m => m.LoginComponent)
  },
  {
    path: 'auth/activation',
    loadComponent: () => import('./features/auth/activation.component').then(m => m.ActivationComponent)
  },
  {
    path: 'auth/mot-de-passe-oublie',
    data: { mode: 'forgot' },
    loadComponent: () => import('./features/auth/password-reset.component').then(m => m.PasswordResetComponent)
  },
  {
    // Lien envoyé par e-mail par auth-service (APP_URL/auth/reinitialiser?token=…)
    path: 'auth/reinitialiser',
    data: { mode: 'reset' },
    loadComponent: () => import('./features/auth/password-reset.component').then(m => m.PasswordResetComponent)
  },
  {
    path: 'client',
    canActivate: [authGuard, roleGuard([Role.CLIENT])],
    loadComponent: () => import('./features/client-portal/client-portal.component').then(m => m.ClientPortalComponent)
  },
  {
    path: '',
    component: ShellComponent,
    canActivate: [authGuard, roleGuard([Role.ADMIN_CABINET, Role.COMPTABLE])],
    children: [
      {
        path: '',
        pathMatch: 'full',
        redirectTo: 'dashboard'
      },
      {
        path: 'dashboard',
        loadComponent: () => import('./features/dashboard/dashboard.component').then(m => m.DashboardComponent)
      },
      {
        path: 'clients',
        loadComponent: () => import('./features/clients/client-list.component').then(m => m.ClientListComponent)
      },
      {
        path: 'factures',
        loadComponent: () => import('./features/factures/facture-list.component').then(m => m.FactureListComponent)
      },
      {
        path: 'factures/:id/validation',
        loadComponent: () => import('./features/factures/facture-validation.component').then(m => m.FactureValidationComponent)
      },
      {
        path: 'comptables',
        canActivate: [roleGuard([Role.ADMIN_CABINET])],
        loadComponent: () => import('./features/comptables/comptables.component').then(m => m.ComptablesComponent)
      }
    ]
  },
  {
    path: '**',
    redirectTo: 'dashboard'
  }
];

