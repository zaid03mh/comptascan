import { Pipe, PipeTransform } from '@angular/core';

@Pipe({
  name: 'montant',
  standalone: true
})
export class MontantPipe implements PipeTransform {
  transform(value: number | null | undefined, devise: string = 'EUR'): string {
    if (value === null || value === undefined || isNaN(value)) {
      return '-';
    }

    // Format du guide Stitch : « 1 250,00 MAD » (montant puis code devise)
    const formatted = new Intl.NumberFormat('fr-FR', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(value);

    return `${formatted} ${(devise || 'EUR').toUpperCase()}`;
  }
}

