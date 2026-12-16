import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

/**
 * Primera respuesta registrada frente a la respuesta final. Compara solo los extremos:
 * no prueba comprensión ni describe lo que ocurrió entre ambas selecciones.
 */
@Component({
  selector: 'app-transition-matrix',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <table>
      <caption>Primera respuesta registrada frente a respuesta final (número de estudiantes)</caption>
      <thead>
        <tr><th scope="col"><span class="sr-only">Primera respuesta</span></th><th scope="col">Final correcta</th><th scope="col">Final incorrecta</th></tr>
      </thead>
      <tbody>
        <tr>
          <th scope="row">Primera correcta</th>
          <td class="ok num">{{ celdas().cc }} @if (describir()) { <span class="desc">Empezó y terminó bien</span> }</td>
          <td class="malo num">{{ celdas().ci }} @if (describir()) { <span class="desc">Empezó bien y terminó mal</span> }</td>
        </tr>
        <tr>
          <th scope="row">Primera incorrecta</th>
          <td class="ok num">{{ celdas().ic }} @if (describir()) { <span class="desc">Empezó mal y terminó bien</span> }</td>
          <td class="neutro num">{{ celdas().ii }} @if (describir()) { <span class="desc">Empezó y terminó mal</span> }</td>
        </tr>
      </tbody>
    </table>
    @if (excluidos() > 0) {
      <p class="nota">No se pudieron ubicar {{ excluidos() }} {{ excluidos() === 1 ? 'caso' : 'casos' }} porque falta el orden confiable de sus selecciones.</p>
    }
  `,
  styles: `
    :host { display: block; }
    table { width: 100%; border: 1px solid var(--color-border); border-radius: var(--radius-control); border-collapse: separate; border-spacing: 0; overflow: hidden; }
    caption { padding-bottom: var(--space-2xs); color: var(--color-ink-muted); font-size: var(--step--1); text-align: left; }
    th, td { padding: var(--space-xs); border-bottom: 1px solid var(--color-border); text-align: center; font-size: 0.9375rem; }
    thead th { background: var(--color-surface-muted); color: var(--color-ink-muted); font-weight: 600; }
    tbody th { background: var(--color-surface-muted); color: var(--color-ink); text-align: left; font-weight: 600; }
    tr:last-child > * { border-bottom: 0; }
    td { font-size: var(--step-1); font-weight: 700; }
    .ok { color: var(--color-success-ink); background: var(--color-success-soft); }
    .malo { color: var(--color-danger-ink); background: var(--color-danger-soft); }
    .neutro { color: var(--color-ink); }
    .desc { display: block; margin-top: var(--space-3xs); font-size: 0.75rem; font-weight: 500; line-height: 1.3; }
    .nota { margin: var(--space-2xs) 0 0; color: var(--color-ink-muted); font-size: var(--step--1); }
  `,
})
export class TransitionMatrixComponent {
  readonly transiciones = input.required<Record<string, number>>();
  readonly excluidos = input(0);
  /** Escribe en cada casilla, en palabras simples, qué grupo de estudiantes representa. */
  readonly describir = input(false);

  protected readonly celdas = computed(() => {
    const t = this.transiciones();
    return {
      cc: t['correcta_a_correcta'] ?? 0,
      ci: t['correcta_a_incorrecta'] ?? 0,
      ic: t['incorrecta_a_correcta'] ?? 0,
      ii: t['incorrecta_a_incorrecta'] ?? 0,
    };
  });
}
