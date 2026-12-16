import { Pipe, PipeTransform } from '@angular/core';
import { etiquetar, TipoEtiqueta } from './etiquetas';

/** {{ valor | etiqueta: 'nivel' }} → texto legible en español. */
@Pipe({ name: 'etiqueta' })
export class EtiquetaPipe implements PipeTransform {
  transform(valor: string | null | undefined, tipo: TipoEtiqueta): string {
    return etiquetar(tipo, valor).texto;
  }
}
