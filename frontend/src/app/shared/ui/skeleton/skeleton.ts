import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export type VarianteSkeleton = 'tile' | 'row' | 'chart' | 'text';

/** Marcador de carga con la forma del contenido final. Se anuncia una sola vez a lectores de pantalla. */
@Component({
  selector: 'app-skeleton',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="grupo" role="status" aria-live="polite">
      <span class="sr-only">Cargando contenido…</span>
      @for (i of repeticiones(); track i) { <div class="bloque" [class]="variante()" aria-hidden="true"></div> }
    </div>
  `,
  styles: `
    :host { display: block; }
    .grupo { display: grid; gap: var(--space-xs); }
    .bloque { border-radius: var(--radius-control); background: linear-gradient(90deg, var(--color-surface-muted) 25%, var(--color-border) 37%, var(--color-surface-muted) 63%); background-size: 400% 100%; animation: brillo 1.4s ease infinite; }
    .tile { height: 7rem; border-radius: var(--radius-card); }
    .row { height: 3rem; }
    .chart { height: 14rem; border-radius: var(--radius-card); }
    .text { height: 1rem; width: 70%; }
    @keyframes brillo { from { background-position: 100% 50%; } to { background-position: 0 50%; } }
    @media (prefers-reduced-motion: reduce) { .bloque { animation: none; } }
  `,
})
export class SkeletonComponent {
  readonly variante = input<VarianteSkeleton>('row');
  readonly cantidad = input(1);
  protected readonly repeticiones = computed(() => Array.from({ length: this.cantidad() }, (_, i) => i));
}
