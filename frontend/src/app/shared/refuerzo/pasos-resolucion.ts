import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { MathTextComponent } from '../components/math-text/math-text';

/** Resolución paso a paso, numerada. Cada paso puede llevar fórmulas. */
@Component({
  selector: 'app-pasos-resolucion',
  imports: [MathTextComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <ol class="pasos" [attr.aria-label]="etiqueta()">
      @for (paso of pasos(); track $index) {
        <li><app-math-text [text]="paso" /></li>
      }
    </ol>
  `,
  styles: `
    .pasos { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; counter-reset: paso; }
    li { position: relative; padding-left: 2.5rem; counter-increment: paso; line-height: 1.6; }
    li::before { content: counter(paso); position: absolute; left: 0; top: 0.1rem; display: grid; place-items: center; width: 1.75rem; height: 1.75rem; border-radius: 50%; background: var(--color-primary-soft); color: var(--color-primary-ink); font-size: 0.875rem; font-weight: 650; }
  `,
})
export class PasosResolucionComponent {
  readonly pasos = input.required<string[]>();
  readonly etiqueta = input('Resolución paso a paso');
}
