import { Injectable, signal } from '@angular/core';

/** État partagé de la coque : tiroir de navigation sur petit écran. */
@Injectable({ providedIn: 'root' })
export class LayoutService {
  readonly navOpen = signal(false);
  /** Nom du cabinet courant, chargé une fois par la barre du haut. */
  readonly cabinetNom = signal('Cabinet');

  toggleNav(): void {
    this.navOpen.update(open => !open);
  }

  closeNav(): void {
    this.navOpen.set(false);
  }
}
