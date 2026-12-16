import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export interface DistribucionLogro {
  bajo_50: number;
  de_50_a_74: number;
  '75_o_mas': number;
}

/** Barra apilada con los tres tramos de logro y su conteo real de estudiantes (no solo el promedio). */
@Component({
  selector: 'app-distribution-bar',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (total() > 0) {
      <div class="barra" role="img" [attr.aria-label]="resumen()">
        @for (t of tramos(); track t.clave) {
          @if (t.cantidad > 0) { <div [class]="t.clave" [style.flex-grow]="t.cantidad"></div> }
        }
      </div>
      <ul class="leyenda">
        @for (t of tramos(); track t.clave) {
          <li><span class="punto" [class]="t.clave" aria-hidden="true"></span><span>{{ t.nombre }}</span><strong class="num">{{ t.cantidad }}</strong><span class="pct num">({{ t.porcentaje }} %)</span></li>
        }
      </ul>
    } @else {
      <p class="vacio">Aún no hay estudiantes con resultados para mostrar la distribución.</p>
    }
  `,
  styles: `
    :host { display: block; }
    .barra { display: flex; gap: 2px; height: 0.875rem; overflow: hidden; border-radius: var(--radius-pill); background: var(--color-surface-muted); }
    .barra > div { min-width: 4px; }
    .reforzar { background: var(--color-danger); }
    .desarrollo { background: var(--color-warning); }
    .logrado { background: var(--color-success); }
    .leyenda { display: grid; gap: var(--space-2xs); margin: var(--space-s) 0 0; padding: 0; list-style: none; }
    li { display: flex; align-items: center; gap: var(--space-2xs); font-size: 0.9375rem; }
    .punto { width: 0.625rem; height: 0.625rem; border-radius: 50%; }
    .pct { color: var(--color-ink-muted); }
    .vacio { margin: 0; color: var(--color-ink-muted); }
  `,
})
export class DistributionBarComponent {
  readonly distribucion = input.required<DistribucionLogro>();

  protected readonly total = computed(() => {
    const d = this.distribucion();
    return d.bajo_50 + d.de_50_a_74 + d['75_o_mas'];
  });

  protected readonly tramos = computed(() => {
    const d = this.distribucion();
    const total = this.total() || 1;
    const filas = [
      { clave: 'reforzar', nombre: 'Por reforzar (menos de 50 %)', cantidad: d.bajo_50 },
      { clave: 'desarrollo', nombre: 'Necesita refuerzo (50 a 74 %)', cantidad: d.de_50_a_74 },
      { clave: 'logrado', nombre: 'Logrado (75 % o más)', cantidad: d['75_o_mas'] },
    ];
    return filas.map(f => ({ ...f, porcentaje: Math.round((f.cantidad / total) * 100) }));
  });

  protected readonly resumen = computed(() =>
    this.tramos().map(t => `${t.cantidad} estudiantes ${t.nombre.toLowerCase()}`).join('; '));
}
