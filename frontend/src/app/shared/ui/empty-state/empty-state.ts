import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { IconComponent } from '../icon/icon';
import { NombreIcono } from '../icon/iconos';

/** Estado vacío: explica por qué no hay datos y, cuando existe, ofrece el siguiente paso. */
@Component({
  selector: 'app-empty-state',
  imports: [IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="vacio">
      <span class="icono"><app-icon [name]="icono()" [size]="24" /></span>
      <h2>{{ titulo() }}</h2>
      @if (descripcion()) { <p>{{ descripcion() }}</p> }
      <div class="accion"><ng-content /></div>
    </div>
  `,
  styles: `
    :host { display: block; }
    .vacio { display: grid; justify-items: center; gap: var(--space-2xs); padding: var(--space-xl) var(--space-m); border: 1px dashed var(--color-border-strong); border-radius: var(--radius-card); background: var(--color-surface); text-align: center; }
    .icono { display: grid; place-items: center; width: 3rem; height: 3rem; border-radius: var(--radius-pill); background: var(--color-primary-soft); color: var(--color-primary); }
    h2 { font-size: var(--step-1); }
    p { max-width: 44ch; margin: 0; color: var(--color-ink-muted); }
    .accion:empty { display: none; }
    .accion { margin-top: var(--space-2xs); }
  `,
})
export class EmptyStateComponent {
  readonly titulo = input.required<string>();
  readonly descripcion = input('');
  readonly icono = input<NombreIcono>('inbox');
}
