import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';
import { IconComponent } from '../icon/icon';

/** Error recuperable: dice qué pasó en lenguaje simple y siempre permite reintentar. */
@Component({
  selector: 'app-error-state',
  imports: [IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="error" role="alert">
      <span class="icono"><app-icon name="triangle-alert" [size]="22" /></span>
      <div class="texto">
        <h2>{{ titulo() }}</h2>
        <p>{{ mensaje() }}</p>
      </div>
      <button type="button" class="btn btn-secondary" (click)="reintentar.emit()">
        <app-icon name="refresh-cw" [size]="16" /> Volver a intentar
      </button>
    </div>
  `,
  styles: `
    :host { display: block; }
    .error { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-s); padding: var(--space-m); border: 1px solid var(--color-danger); border-radius: var(--radius-card); background: var(--color-danger-soft); color: var(--color-danger-ink); }
    .icono { display: grid; place-items: center; width: 2.5rem; height: 2.5rem; border-radius: var(--radius-pill); background: var(--color-surface); color: var(--color-danger); }
    .texto { flex: 1 1 16rem; }
    h2 { font-size: var(--step-0); color: inherit; }
    p { margin: var(--space-3xs) 0 0; }
  `,
})
export class ErrorStateComponent {
  readonly titulo = input('No pudimos cargar esta información');
  readonly mensaje = input('Revisa tu conexión e inténtalo de nuevo.');
  readonly reintentar = output<void>();
}
