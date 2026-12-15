import { Component, DestroyRef, ElementRef, HostListener, ViewChild, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { NavigationEnd, Router, RouterModule } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { filter } from 'rxjs/operators';
import { SidebarComponent } from './sidebar.component';
import { TopbarComponent } from './topbar.component';
import { LayoutService } from '../core/services/layout.service';

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [CommonModule, RouterModule, SidebarComponent, TopbarComponent],
  template: `
    <a class="skip-link" href="#contenu-principal">Aller au contenu</a>
    <div class="app-layout" [class.nav-open]="layout.navOpen()">
      <div class="frame">
        <app-sidebar></app-sidebar>
        <div class="scrim" (click)="layout.closeNav()" aria-hidden="true"></div>
        <div class="main-content">
          <app-topbar></app-topbar>
          <main id="contenu-principal" class="page-container" tabindex="-1">
            <div #page class="page-inner">
              <router-outlet (activate)="replayEnter()"></router-outlet>
            </div>
          </main>
        </div>
      </div>
    </div>
  `,
  styles: [`
    /* Cadre arrondi flottant : barre latérale posée sur le cadre, contenu dans un panneau blanc */
    .app-layout {
      min-height: 100vh;
      min-height: 100dvh;
      width: 100%;
      padding: var(--space-3);
      background-color: var(--color-bg);
    }
    .frame {
      display: flex;
      gap: var(--space-2);
      min-height: calc(100dvh - 2 * var(--space-3));
      padding: var(--space-2);
      background: var(--color-frame);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-2xl);
    }
    .main-content {
      flex: 1;
      display: flex;
      flex-direction: column;
      min-width: 0;
      background: var(--color-surface);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-xl);
    }
    .page-container {
      flex: 1;
      padding: var(--space-3) var(--space-6) var(--space-6);
      outline: none;
    }
    .page-inner {
      max-width: var(--content-max);
      margin: 0 auto;
    }
    .page-inner.page-enter {
      animation: page-enter var(--dur-slow) var(--ease-out) both;
    }
    .scrim {
      display: none;
    }

    /* Tablette et mobile : plus de cadre, la barre latérale devient un tiroir */
    @media (max-width: 1023px) {
      .app-layout {
        padding: 0;
        background: var(--color-surface);
      }
      .frame {
        padding: 0;
        gap: 0;
        border: none;
        border-radius: 0;
        background: var(--color-surface);
        min-height: 100dvh;
      }
      .main-content {
        border: none;
        border-radius: 0;
      }
      .page-container {
        padding: var(--space-3) var(--space-4) var(--space-5);
      }
      .scrim {
        display: block;
        position: fixed;
        inset: 0;
        z-index: 40;
        background: var(--color-scrim);
        opacity: 0;
        pointer-events: none;
        transition: opacity var(--dur-base) ease;
      }
      .nav-open .scrim {
        opacity: 1;
        pointer-events: auto;
      }
    }
  `]
})
export class ShellComponent {
  readonly layout = inject(LayoutService);
  @ViewChild('page', { static: true }) private page!: ElementRef<HTMLElement>;

  constructor() {
    inject(Router).events
      .pipe(filter(e => e instanceof NavigationEnd), takeUntilDestroyed(inject(DestroyRef)))
      .subscribe(() => this.layout.closeNav());
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.layout.closeNav();
  }

  /** Rejoue l'animation d'entrée à chaque nouvelle page. */
  replayEnter(): void {
    const el = this.page.nativeElement;
    el.classList.remove('page-enter');
    void el.offsetWidth;
    el.classList.add('page-enter');
  }
}
