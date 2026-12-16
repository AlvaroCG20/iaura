import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { VisualAreaFactorizacion } from '../../../core/models/analitica.model';

const LADO_X = 110;      // lo que mide "x" en el dibujo
const TOPE = 130;        // lo máximo que ocupa el bloque de las constantes
const ORIGEN = 34;       // espacio para las etiquetas de los lados

export interface Rectangulo { x: number; y: number; ancho: number; alto: number; texto: string; clase: string }

/** Cálculo del dibujo sin DOM, para poder probarlo. Horizontal: x y q; vertical: x y p. */
export function calcularAreas(v: VisualAreaFactorizacion): { rectangulos: Rectangulo[]; ancho: number; alto: number; lados: { arriba: [string, number][]; izquierda: [string, number][] } } {
  const unidad = Math.min(20, TOPE / Math.max(v.p, v.q));
  const anchoQ = v.q * unidad;
  const altoP = v.p * unidad;
  const rectangulos: Rectangulo[] = [
    { x: ORIGEN, y: ORIGEN, ancho: LADO_X, alto: LADO_X, texto: 'x²', clase: 'a' },
    { x: ORIGEN + LADO_X, y: ORIGEN, ancho: anchoQ, alto: LADO_X, texto: `${v.q}x`, clase: 'b' },
    { x: ORIGEN, y: ORIGEN + LADO_X, ancho: LADO_X, alto: altoP, texto: `${v.p}x`, clase: 'b' },
    { x: ORIGEN + LADO_X, y: ORIGEN + LADO_X, ancho: anchoQ, alto: altoP, texto: `${v.p * v.q}`, clase: 'c' },
  ];
  return {
    rectangulos,
    ancho: ORIGEN + LADO_X + anchoQ + 8,
    alto: ORIGEN + LADO_X + altoP + 8,
    lados: {
      arriba: [['x', ORIGEN + LADO_X / 2], [String(v.q), ORIGEN + LADO_X + anchoQ / 2]],
      izquierda: [['x', ORIGEN + LADO_X / 2], [String(v.p), ORIGEN + LADO_X + altoP / 2]],
    },
  };
}

/**
 * Modelo de área para factorizar x² + bx + c = (x + p)(x + q). Los datos llegan verificados del servidor
 * (`analytics/visuales.py`); aquí solo se dibujan. Estático, con descripción en texto para lectores de pantalla.
 */
@Component({
  selector: 'app-modelo-area',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure>
      <svg [attr.viewBox]="'0 0 ' + d().ancho + ' ' + d().alto" role="img" [attr.aria-label]="visual().descripcion">
        @for (r of d().rectangulos; track r.texto + r.x + r.y) {
          <rect [class]="'bloque ' + r.clase" [attr.x]="r.x" [attr.y]="r.y" [attr.width]="r.ancho" [attr.height]="r.alto" rx="3" />
          <text class="area" [attr.x]="r.x + r.ancho / 2" [attr.y]="r.y + r.alto / 2" text-anchor="middle" dominant-baseline="middle">{{ r.texto }}</text>
        }
        @for (l of d().lados.arriba; track $index) { <text class="lado" [attr.x]="l[1]" y="22" text-anchor="middle">{{ l[0] }}</text> }
        @for (l of d().lados.izquierda; track $index) { <text class="lado" x="17" [attr.y]="l[1]" text-anchor="middle" dominant-baseline="middle">{{ l[0] }}</text> }
      </svg>
      <figcaption>{{ visual().descripcion }}</figcaption>
    </figure>
  `,
  styles: `
    :host { display: block; }
    figure { display: grid; gap: var(--space-xs); margin: 0; max-width: 22rem; }
    svg { width: 100%; height: auto; }
    .bloque { stroke: var(--color-surface); stroke-width: 2; }
    .a { fill: var(--color-primary-soft); }
    .b { fill: var(--color-warning-soft); }
    .c { fill: var(--color-success-soft); }
    .area { fill: var(--color-ink); font-size: 15px; font-weight: 700; }
    .lado { fill: var(--color-ink-muted); font-size: 13px; font-style: italic; font-weight: 600; }
    figcaption { color: var(--color-ink-muted); font-size: var(--step--1); }
  `,
})
export class ModeloAreaComponent {
  readonly visual = input.required<VisualAreaFactorizacion>();
  protected readonly d = computed(() => calcularAreas(this.visual()));
}
