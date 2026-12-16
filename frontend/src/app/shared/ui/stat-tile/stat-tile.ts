import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { TonoEtiqueta } from '../../../core/i18n/etiquetas';
import { IconComponent } from '../icon/icon';
import { NombreIcono } from '../icon/iconos';
import { InfoTipComponent } from '../info-tip/info-tip';

/** Indicador principal: cifra grande, contexto con su denominador y explicación opcional. */
@Component({
  selector: 'app-stat-tile',
  imports: [IconComponent, InfoTipComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <article class="tile">
      <header>
        <span class="etiqueta">{{ etiqueta() }}@if (explicacion()) { <app-info-tip [texto]="explicacion()" [etiqueta]="etiqueta()" /> }</span>
        @if (icono()) { <span class="icono" [class]="tono()"><app-icon [name]="icono() || 'info'" [size]="18" /></span> }
      </header>
      <p class="valor num">{{ valor() ?? '—' }}</p>
      @if (detalle()) { <p class="detalle">{{ detalle() }}</p> }
    </article>
  `,
  styles: `
    :host { display: block; min-width: 0; }
    .tile { height: 100%; padding: var(--space-s) var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); box-shadow: var(--shadow-sm); transition: box-shadow var(--dur) var(--ease), border-color var(--dur) var(--ease); }
    .tile:hover { border-color: var(--color-border-strong); box-shadow: var(--shadow-md); }
    header { display: flex; align-items: center; justify-content: space-between; gap: var(--space-xs); }
    .etiqueta { display: inline-flex; align-items: center; gap: var(--space-3xs); color: var(--color-ink-muted); font-size: 0.875rem; font-weight: 500; }
    .icono { display: inline-grid; place-items: center; width: 2.25rem; height: 2.25rem; border-radius: var(--radius-control); }
    .icono.primary, .icono.neutral { background: var(--color-primary-soft); color: var(--color-primary); }
    .icono.success { background: var(--color-success-soft); color: var(--color-success-ink); }
    .icono.warning { background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .icono.danger { background: var(--color-danger-soft); color: var(--color-danger-ink); }
    .valor { margin: var(--space-2xs) 0 0; color: var(--color-ink); font-size: var(--step-4); font-weight: 700; line-height: 1.1; letter-spacing: -0.02em; }
    .detalle { margin: var(--space-3xs) 0 0; color: var(--color-ink-muted); font-size: var(--step--1); }
  `,
})
export class StatTileComponent {
  readonly etiqueta = input.required<string>();
  readonly valor = input<string | number | null>(null);
  readonly detalle = input('');
  readonly icono = input<NombreIcono | ''>('');
  readonly tono = input<TonoEtiqueta>('primary');
  readonly explicacion = input('');
}
