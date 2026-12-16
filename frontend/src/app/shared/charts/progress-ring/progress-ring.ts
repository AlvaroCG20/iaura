import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { formatearPorcentaje, limitarPorcentaje, tonoPorLogro } from '../logro';

const RADIO = 52;
const CIRCUNFERENCIA = 2 * Math.PI * RADIO;

/** Anillo de logro para los inicios. Muestra "Sin datos" en lugar de un 0 inventado cuando no hay evidencia. */
@Component({
  selector: 'app-progress-ring',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure>
      <svg viewBox="0 0 120 120" role="img" [attr.aria-label]="descripcion()">
        <circle class="pista" cx="60" cy="60" [attr.r]="radio" />
        @if (valor() !== null) {
          <circle class="arco" [class]="tono()" cx="60" cy="60" [attr.r]="radio" [attr.stroke-dasharray]="trazo()" transform="rotate(-90 60 60)" />
        }
      </svg>
      <figcaption>
        <strong class="num">{{ valor() === null ? '—' : texto() }}</strong>
        <span>{{ leyenda() }}</span>
      </figcaption>
    </figure>
  `,
  styles: `
    :host { display: block; }
    figure { position: relative; display: grid; place-items: center; width: min(100%, 12rem); margin: 0 auto; aspect-ratio: 1; }
    svg { grid-area: 1 / 1; width: 100%; height: 100%; }
    circle { fill: none; stroke-width: 10; stroke-linecap: round; }
    .pista { stroke: var(--color-surface-muted); }
    .arco { transition: stroke-dasharray var(--dur-slow) var(--ease); }
    .success { stroke: var(--color-success); }
    .warning { stroke: var(--color-warning); }
    .danger { stroke: var(--color-danger); }
    .neutral { stroke: var(--color-ink-subtle); }
    figcaption { grid-area: 1 / 1; display: grid; justify-items: center; gap: 0; text-align: center; }
    strong { font-size: var(--step-3); font-weight: 700; line-height: 1.1; letter-spacing: -0.02em; }
    span { color: var(--color-ink-muted); font-size: var(--step--1); }
  `,
})
export class ProgressRingComponent {
  readonly valor = input.required<number | null>();
  readonly leyenda = input('de logro');

  protected readonly radio = RADIO;
  protected readonly tono = computed(() => tonoPorLogro(this.valor()));
  protected readonly texto = computed(() => formatearPorcentaje(this.valor()));
  protected readonly trazo = computed(() => {
    const largo = (limitarPorcentaje(this.valor()) / 100) * CIRCUNFERENCIA;
    return `${largo} ${CIRCUNFERENCIA}`;
  });
  protected readonly descripcion = computed(() =>
    this.valor() === null ? 'Sin datos de logro todavía' : `Logro: ${this.texto()}`);
}
