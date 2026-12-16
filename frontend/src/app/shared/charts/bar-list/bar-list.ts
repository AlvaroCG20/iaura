import { ChangeDetectionStrategy, Component, computed, input, output } from '@angular/core';
import { formatearPorcentaje, limitarPorcentaje, tonoPorLogro } from '../logro';

export interface BarItem {
  id: string | number;
  etiqueta: string;
  /** Porcentaje 0–100, o null cuando no hay evidencia. */
  valor: number | null;
  /** Denominador visible, p. ej. "12 de 20 respuestas correctas". */
  detalle?: string;
}

/** Barras horizontales ordenadas por logro. Cada fila lleva su texto: el color nunca es el único canal. */
@Component({
  selector: 'app-bar-list',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <ul class="lista" [attr.aria-label]="etiqueta()">
      @for (item of ordenados(); track item.id) {
        <li>
          <div class="cabecera">
            @if (seleccionable()) {
              <button type="button" class="nombre enlace" (click)="seleccionar.emit(item)">{{ item.etiqueta }}</button>
            } @else {
              <span class="nombre">{{ item.etiqueta }}</span>
            }
            <span class="porcentaje num">{{ formato(item.valor) }}</span>
          </div>
          <div class="pista" aria-hidden="true"><div class="relleno" [class]="tono(item.valor)" [style.width.%]="ancho(item.valor)"></div></div>
          @if (item.detalle) { <span class="detalle">{{ item.detalle }}</span> }
        </li>
      } @empty {
        <li class="sin-datos">Aún no hay datos para mostrar.</li>
      }
    </ul>
  `,
  styles: `
    :host { display: block; }
    .lista { display: grid; gap: var(--space-s); margin: 0; padding: 0; list-style: none; }
    li { display: grid; gap: var(--space-3xs); }
    .cabecera { display: flex; align-items: baseline; justify-content: space-between; gap: var(--space-s); }
    .nombre { font-size: 0.9375rem; font-weight: 500; color: var(--color-ink); text-align: left; }
    .enlace { padding: 0; border: 0; background: none; cursor: pointer; }
    .enlace:hover { color: var(--color-primary); text-decoration: underline; }
    .porcentaje { flex: none; font-weight: 700; }
    .pista { height: 0.5rem; overflow: hidden; border-radius: var(--radius-pill); background: var(--color-surface-muted); }
    .relleno { height: 100%; min-width: 2px; border-radius: var(--radius-pill); transition: width var(--dur-slow) var(--ease); }
    .success { background: var(--color-success); }
    .warning { background: var(--color-warning); }
    .danger { background: var(--color-danger); }
    .neutral { background: var(--color-ink-subtle); }
    .detalle { color: var(--color-ink-muted); font-size: var(--step--1); }
    .sin-datos { color: var(--color-ink-muted); }
  `,
})
export class BarListComponent {
  readonly items = input.required<BarItem[]>();
  readonly etiqueta = input.required<string>();
  readonly orden = input<'asc' | 'desc' | 'ninguno'>('asc');
  readonly seleccionable = input(false);
  readonly seleccionar = output<BarItem>();

  /** Por defecto, de menor a mayor logro: lo que requiere atención aparece primero. Los sin dato van al final. */
  protected readonly ordenados = computed(() => {
    const lista = [...this.items()];
    const o = this.orden();
    if (o === 'ninguno') return lista;
    const factor = o === 'asc' ? 1 : -1;
    return lista.sort((a, b) => {
      if (a.valor === null) return 1;
      if (b.valor === null) return -1;
      return (a.valor - b.valor) * factor;
    });
  });

  protected formato = formatearPorcentaje;
  protected tono = tonoPorLogro;
  protected ancho = limitarPorcentaje;
}
