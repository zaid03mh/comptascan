import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-empty-state',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="empty-state-container">
      <div class="icon-circle">
        <span class="material-icons-outlined icon">{{ icon }}</span>
      </div>
      <h3 class="title">{{ title }}</h3>
      <p class="description">{{ description }}</p>
      <ng-content></ng-content>
    </div>
  `,
  styles: [`
    .empty-state-container {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 48px 24px;
      text-align: center;
      background: var(--color-surface);
      border-radius: var(--radius-md);
      border: 1px dashed var(--border-color);
    }
    .icon-circle {
      width: 64px;
      height: 64px;
      border-radius: 50%;
      background-color: var(--primary-light);
      display: flex;
      align-items: center;
      justify-content: center;
      margin-bottom: 16px;
    }
    .icon {
      font-size: 32px;
      color: var(--primary-color);
    }
    .title {
      font-size: 1.125rem;
      font-weight: 600;
      color: var(--text-main);
      margin: 0 0 8px 0;
    }
    .description {
      font-size: 0.875rem;
      color: var(--text-muted);
      max-width: 420px;
      margin: 0 0 20px 0;
      line-height: 1.5;
    }
  `]
})
export class EmptyStateComponent {
  @Input() icon: string = 'inbox';
  @Input() title: string = 'Aucune donnée disponible';
  @Input() description: string = 'Aucun élément ne correspond à votre recherche ou aucun document n\'a encore été envoyé.';
}

