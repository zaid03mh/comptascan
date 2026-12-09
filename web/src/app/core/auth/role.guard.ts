import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from './auth.service';
import { Role } from '../models/user.model';

export const roleGuard = (allowedRoles: Role[]): CanActivateFn => {
  return () => {
    const authService = inject(AuthService);
    const router = inject(Router);

    if (authService.hasRole(allowedRoles)) {
      return true;
    }

    // Rôle non autorisé : retour au tableau de bord, ou à la connexion si
    // le tableau de bord lui-même est interdit (évite une boucle de redirection)
    if (authService.hasRole(Role.CLIENT)) {
      return router.createUrlTree(['/client']);
    }

    return authService.hasRole([Role.ADMIN_CABINET, Role.COMPTABLE])
      ? router.createUrlTree(['/dashboard'])
      : router.createUrlTree(['/auth/login']);
  };
};

