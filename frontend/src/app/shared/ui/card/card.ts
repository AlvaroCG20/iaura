import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { InfoTipComponent } from '../info-tip/info-tip';

/** Tarjeta base: borde suave, radio de 14 px y encabezado opcional con explicación del indicador. */
@Component({
  selector: 'app-card',
  imports: [InfoTipComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="card" [class.compacta]="compacta()" [attr.aria-label]="titulo() || null">
      @if (titulo() || descripcion()) {
        <header>
          <div class="textos">
            @if (titulo()) {
              <h2>{{ titulo() }}@if (explicacion()) { <app-info-tip [texto]="explicacion()" [etiqueta]="titulo()" /> }</h2>
            }
            @if (descripcion()) { <p>{{ descripcion() }}</p> }
          </div>
          <div class="acciones"><ng-content select="[acciones]" /></div>
        </header>
      }
      <ng-content />
    </section>
  `,
  styles: `
    :host { display: block; min-width: 0; }
    .card { height: 100%; padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); box-shadow: var(--shadow-sm); }
    .card.compacta { padding: var(--space-s); }
    header { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: var(--space-xs); margin-bottom: var(--space-s); }
    h2 { display: flex; align-items: center; gap: var(--space-3xs); font-size: var(--step-1); font-weight: 650; }
    p { margin: var(--space-3xs) 0 0; color: var(--color-ink-muted); font-size: 0.9375rem; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .acciones:empty { display: none; }
  `,
})
export class CardComponent {
  readonly titulo = input('');
  readonly descripcion = input('');
  readonly explicacion = input('');
  readonly compacta = input(false);
}
