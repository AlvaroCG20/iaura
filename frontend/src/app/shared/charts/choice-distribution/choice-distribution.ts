import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { MathTextComponent } from '../../components/math-text/math-text';
import { IconComponent } from '../../ui/icon/icon';
import { formatearPorcentaje } from '../logro';

export interface AlternativaDistribuida {
  id_alternativa: number;
  texto: string;
  es_correcta: boolean;
  n_finales: number;
  porcentaje: number;
}

/**
 * Alternativa final elegida por cada estudiante. Incluye las que nadie eligió (0) para no sesgar la lectura.
 * La correcta se marca con ícono y texto, además del color.
 */
@Component({
  selector: 'app-choice-distribution',
  imports: [MathTextComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <ul class="alternativas" [attr.aria-label]="'Alternativas elegidas por ' + total() + ' estudiantes'">
      @for (a of alternativas(); track a.id_alternativa; let i = $index) {
        <li [class.correcta]="a.es_correcta">
          <span class="letra" aria-hidden="true">{{ letra(i) }}</span>
          <div class="cuerpo">
            <div class="texto">
              <app-math-text [text]="a.texto" />
              @if (a.es_correcta) { <span class="marca"><app-icon name="circle-check" [size]="16" /> Respuesta correcta</span> }
            </div>
            <div class="pista" aria-hidden="true"><div class="relleno" [style.width.%]="a.porcentaje"></div></div>
          </div>
          <span class="cifra num"><strong>{{ a.n_finales }}</strong> de {{ total() }} · {{ fmt(a.porcentaje) }}</span>
        </li>
      }
    </ul>
  `,
  styles: `
    :host { display: block; }
    .alternativas { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: var(--space-xs); padding: var(--space-xs); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); }
    li.correcta { border-color: var(--color-success); background: var(--color-success-soft); }
    .letra { display: grid; place-items: center; width: 1.75rem; height: 1.75rem; border-radius: var(--radius-pill); background: var(--color-surface-muted); color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 700; }
    .correcta .letra { background: var(--color-success); color: var(--color-on-primary); }
    .cuerpo { display: grid; gap: var(--space-2xs); min-width: 0; }
    .texto { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); overflow-wrap: anywhere; }
    .marca { display: inline-flex; align-items: center; gap: 0.25rem; color: var(--color-success-ink); font-size: 0.8125rem; font-weight: 700; }
    .pista { height: 0.5rem; overflow: hidden; border-radius: var(--radius-pill); background: var(--color-surface-muted); }
    .correcta .pista { background: var(--color-surface); }
    .relleno { height: 100%; border-radius: var(--radius-pill); background: var(--color-primary); transition: width var(--dur-slow) var(--ease); }
    .correcta .relleno { background: var(--color-success); }
    .cifra { color: var(--color-ink-muted); font-size: 0.875rem; white-space: nowrap; }
    @media (max-width: 36rem) { li { grid-template-columns: auto minmax(0, 1fr); } .cifra { grid-column: 2; } }
  `,
})
export class ChoiceDistributionComponent {
  readonly alternativas = input.required<AlternativaDistribuida[]>();
  readonly total = input.required<number>();
  protected readonly fmt = formatearPorcentaje;
  protected letra(indice: number): string { return String.fromCharCode(65 + indice); }
}
