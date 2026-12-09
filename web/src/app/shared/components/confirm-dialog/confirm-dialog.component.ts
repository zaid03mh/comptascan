import { Component, Inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';

export interface ConfirmDialogData {
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  isDestructive?: boolean;
  /** Si renseigné, affiche un champ texte ; le dialogue se ferme alors avec le texte saisi. */
  reasonLabel?: string;
  reasonDefault?: string;
}

@Component({
  selector: 'app-confirm-dialog',
  standalone: true,
  imports: [CommonModule, FormsModule, MatDialogModule, MatButtonModule],
  template: `
    <h2 mat-dialog-title>{{ data.title }}</h2>
    <mat-dialog-content>
      <p>{{ data.message }}</p>
      <label *ngIf="data.reasonLabel" class="reason">
        <span>{{ data.reasonLabel }}</span>
        <textarea rows="3" [(ngModel)]="reason"></textarea>
      </label>
    </mat-dialog-content>
    <mat-dialog-actions align="end">
      <button mat-button (click)="onCancel()">{{ data.cancelText || 'Annuler' }}</button>
      <button 
        mat-flat-button 
        [color]="data.isDestructive ? 'warn' : 'primary'"
        (click)="onConfirm()">
        {{ data.confirmText || 'Confirmer' }}
      </button>
    </mat-dialog-actions>
  `,
  styles: [`
    mat-dialog-content p {
      font-size: 0.95rem;
      color: var(--color-text-muted);
      line-height: 1.5;
      margin: 12px 0;
    }
    .reason {
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--color-text);
    }
    .reason textarea {
      font: inherit;
      font-weight: 400;
      padding: 8px 10px;
      border: 1px solid var(--color-border-strong);
      border-radius: 6px;
      resize: vertical;
    }
  `]
})
export class ConfirmDialogComponent {
  public reason = '';

  constructor(
    public dialogRef: MatDialogRef<ConfirmDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: ConfirmDialogData
  ) {
    this.reason = data.reasonDefault || '';
  }

  onCancel(): void {
    this.dialogRef.close(false);
  }

  onConfirm(): void {
    this.dialogRef.close(this.data.reasonLabel ? this.reason.trim() : true);
  }
}

