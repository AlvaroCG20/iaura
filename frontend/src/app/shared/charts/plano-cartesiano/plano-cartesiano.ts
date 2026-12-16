import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { VisualPlanoRectas } from '../../../core/models/analitica.model';
import { MathTextComponent } from '../../components/math-text/math-text';

const MITAD = 150;       // el plano ocupa 300 × 300 y el origen está al centro
const ALCANCE = 126;     // píxeles desde el origen hasta el borde dibujable
const DIVISIONES = 5;
const ESCALONES = [5, 10, 20, 50];

export interface Geometria {
  extension: number;
  paso: number;
  marcas: { valor: number; px: number }[];
  rectas: { x1: number; y1: number; x2: number; y2: number }[];
  punto: { cx: number; cy: number; texto: string } | null;
}

/** Menor valor "redondo" (5, 10, 20, 50, 100, 200…) que contiene todos los puntos clave con un poco de aire. */
export function extensionNecesaria(v: VisualPlanoRectas): number {
  const claves: number[] = [];
  for (const r of v.rectas) {
    if (r.a !== 0) claves.push(Math.abs(r.c / r.a));
    if (r.b !== 0) claves.push(Math.abs(r.c / r.b));
  }
  if (v.punto) claves.push(Math.abs(v.punto.x), Math.abs(v.punto.y));
  const necesaria = Math.max(0, ...claves) * 1.25;
  let potencia = 1;
  for (;;) {
    for (const e of ESCALONES) if (e * potencia >= necesaria) return e * potencia;
    potencia *= 10;
  }
}

/** Todo el cálculo del dibujo vive aquí (sin DOM) para poder probarlo. */
export function calcularGeometria(v: VisualPlanoRectas): Geometria {
  const extension = extensionNecesaria(v);
  const escala = ALCANCE / extension;
  const px = (x: number) => MITAD + x * escala;
  const py = (y: number) => MITAD - y * escala;
  const paso = extension / DIVISIONES;
  const marcas = Array.from({ length: DIVISIONES * 2 + 1 }, (_, i) => (i - DIVISIONES) * paso).filter(valor => valor !== 0)
    .map(valor => ({ valor, px: px(valor) }));
  const rectas = v.rectas.map(r => {
    // Se extiende más allá del borde y el recorte del SVG la corta justo en el marco.
    const L = extension * 1.5;
    return r.b === 0
      ? { x1: px(r.c / r.a), y1: py(-L), x2: px(r.c / r.a), y2: py(L) }
      : { x1: px(-L), y1: py((r.c + r.a * L) / r.b), x2: px(L), y2: py((r.c - r.a * L) / r.b) };
  });
  const punto = v.punto ? { cx: px(v.punto.x), cy: py(v.punto.y), texto: `(${v.punto.x}, ${v.punto.y})` } : null;
  return { extension, paso, marcas, rectas, punto };
}

let contador = 0;

/**
 * Plano cartesiano con una o dos rectas. Los datos llegan ya verificados del servidor (`analytics/visuales.py`);
 * este componente solo los dibuja. Es estático (sin animaciones) y trae descripción en texto para lectores de pantalla.
 */
@Component({
  selector: 'app-plano-cartesiano',
  imports: [MathTextComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <figure>
      <svg viewBox="0 0 300 300" role="img" [attr.aria-label]="visual().descripcion">
        <defs><clipPath [attr.id]="idRecorte"><rect x="12" y="12" width="276" height="276" /></clipPath></defs>
        <rect class="marco" x="12" y="12" width="276" height="276" rx="6" />
        @for (m of g().marcas; track m.valor) {
          <line class="cuadricula" [attr.x1]="m.px" y1="12" [attr.x2]="m.px" y2="288" />
          <line class="cuadricula" x1="12" [attr.y1]="300 - m.px" x2="288" [attr.y2]="300 - m.px" />
        }
        <line class="eje" x1="12" y1="150" x2="288" y2="150" />
        <line class="eje" x1="150" y1="12" x2="150" y2="288" />
        @for (m of g().marcas; track m.valor) {
          <text class="marca" [attr.x]="m.px" y="162" text-anchor="middle">{{ m.valor }}</text>
          <text class="marca" x="144" [attr.y]="300 - m.px + 3" text-anchor="end">{{ m.valor }}</text>
        }
        <text class="nombre-eje" x="284" y="143" text-anchor="end">x</text>
        <text class="nombre-eje" x="156" y="24">y</text>
        <g [attr.clip-path]="'url(#' + idRecorte + ')'">
          @for (r of g().rectas; track $index) {
            <line [class]="'recta recta-' + $index" [attr.x1]="r.x1" [attr.y1]="r.y1" [attr.x2]="r.x2" [attr.y2]="r.y2" />
          }
        </g>
        @if (g().punto; as p) {
          <circle class="punto" [attr.cx]="p.cx" [attr.cy]="p.cy" r="5" />
          <text class="etiqueta-punto" [attr.x]="p.cx" [attr.y]="p.cy - 10" [attr.text-anchor]="p.cx > 220 ? 'end' : 'middle'">{{ p.texto }}</text>
        }
      </svg>
      <figcaption>
        <ul class="leyenda">
          @for (r of visual().rectas; track $index) {
            <li><svg class="muestra" viewBox="0 0 28 8" aria-hidden="true"><line [class]="'recta recta-' + $index" x1="0" y1="4" x2="28" y2="4" /></svg>
              <app-math-text [text]="'$' + r.ecuacion + '$'" /></li>
          }
        </ul>
        <p>{{ visual().descripcion }}</p>
      </figcaption>
    </figure>
  `,
  styles: `
    :host { display: block; }
    figure { display: grid; gap: var(--space-xs); margin: 0; max-width: 22rem; }
    svg { width: 100%; height: auto; }
    .marco { fill: var(--color-surface); stroke: var(--color-border); stroke-width: 1; }
    .cuadricula { stroke: var(--color-border); stroke-width: 0.5; }
    .eje { stroke: var(--color-ink-muted); stroke-width: 1.25; }
    .marca { fill: var(--color-ink-muted); font-size: 9px; }
    .nombre-eje { fill: var(--color-ink); font-size: 11px; font-style: italic; }
    .recta { stroke-width: 2.5; stroke-linecap: round; fill: none; }
    .recta-0 { stroke: var(--color-primary); }
    .recta-1 { stroke: var(--color-warning); stroke-dasharray: 7 4; }
    .punto { fill: var(--color-danger); stroke: var(--color-surface); stroke-width: 2; }
    .etiqueta-punto { fill: var(--color-ink); font-size: 11px; font-weight: 700; paint-order: stroke; stroke: var(--color-surface); stroke-width: 3px; }
    figcaption { display: grid; gap: var(--space-2xs); color: var(--color-ink-muted); font-size: var(--step--1); }
    figcaption p { margin: 0; }
    .leyenda { display: flex; flex-wrap: wrap; gap: var(--space-2xs) var(--space-s); margin: 0; padding: 0; list-style: none; color: var(--color-ink); }
    .leyenda li { display: inline-flex; align-items: center; gap: var(--space-2xs); }
    .muestra { width: 1.75rem; height: 0.5rem; }
  `,
})
export class PlanoCartesianoComponent {
  readonly visual = input.required<VisualPlanoRectas>();

  protected readonly idRecorte = `plano-${++contador}`;
  protected readonly g = computed(() => calcularGeometria(this.visual()));
}
