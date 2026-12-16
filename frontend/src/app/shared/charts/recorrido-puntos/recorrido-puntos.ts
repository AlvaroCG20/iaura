import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export type EstadoPunto = 'normal' | 'marcada';

const PASO = 22;
const RADIO = 7;

/** Un punto por pregunta; las `marcadas` (sin ver o sin responder) se dibujan distinto. Cálculo sin DOM, para probarlo. */
export function calcularPuntos(total: number, marcadas: number[]): { numero: number; x: number; estado: EstadoPunto }[] {
  const marcadasSet = new Set(marcadas);
  return Array.from({ length: Math.max(total, 0) }, (_, i) => ({
    numero: i + 1, x: RADIO + 1 + i * PASO, estado: marcadasSet.has(i + 1) ? 'marcada' : 'normal',
  }));
}

/**
 * Recorrido de la actividad: una fila de puntos, uno por pregunta. Estático (sin animaciones) y con descripción
 * en texto para lectores de pantalla.
 */
@Component({
  selector: 'app-recorrido-puntos',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure>
      <svg [attr.viewBox]="'0 0 ' + ancho() + ' 20'" [attr.width]="ancho()" height="20" role="img" [attr.aria-label]="descripcion()">
        @for (p of puntos(); track p.numero) {
          <circle [attr.cx]="p.x" cy="10" [attr.r]="radio" [class.marcada]="p.estado === 'marcada'" />
        }
      </svg>
      <figcaption>{{ leyenda() }}</figcaption>
    </figure>
  `,
  styles: `
    figure { margin: 0; display: grid; gap: var(--space-3xs); overflow-x: auto; }
    circle { fill: var(--color-primary); }
    circle.marcada { fill: var(--color-surface); stroke: var(--color-warning-ink, var(--color-ink)); stroke-width: 2; }
    figcaption { color: var(--color-ink-muted); font-size: 0.8125rem; }
  `,
})
export class RecorridoPuntosComponent {
  readonly total = input.required<number>();
  readonly marcadas = input<number[]>([]);
  /** Qué significa un punto vacío, p. ej. «sin ver» o «sin responder». */
  readonly significado = input('marcada');

  protected readonly radio = RADIO;
  protected readonly puntos = computed(() => calcularPuntos(this.total(), this.marcadas()));
  protected readonly ancho = computed(() => Math.max(this.total(), 1) * PASO);
  protected readonly leyenda = computed(() => {
    const n = this.marcadas().length;
    return n
      ? `${this.total()} preguntas · ${n} ${n === 1 ? 'punto vacío' : 'puntos vacíos'}: ${this.significado()}`
      : `${this.total()} preguntas`;
  });
  protected readonly descripcion = computed(() => {
    const m = this.marcadas();
    return `Recorrido de ${this.total()} preguntas.` + (m.length ? ` ${this.significado()}: ${m.join(', ')}.` : '');
  });
}
