import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { TonoEtiqueta } from '../../../core/i18n/etiquetas';

/** Estado en una palabra. El significado siempre va en el texto; el color solo lo refuerza. */
@Component({
  selector: 'app-status-pill',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `<span class="pill" [class]="tono()">{{ texto() }}</span>`,
  styles: `
    :host { display: inline-flex; }
    .pill { display: inline-flex; align-items: center; gap: 0.375rem; padding: 0.125rem var(--space-xs); border-radius: var(--radius-pill); font-size: 0.8125rem; font-weight: 600; line-height: 1.5; white-space: nowrap; }
    .pill::before { content: ''; width: 0.4rem; height: 0.4rem; border-radius: 50%; background: currentColor; }
    .neutral { background: var(--color-surface-muted); color: var(--color-ink-muted); }
    .primary { background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .success { background: var(--color-success-soft); color: var(--color-success-ink); }
    .warning { background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .danger { background: var(--color-danger-soft); color: var(--color-danger-ink); }
  `,
})
export class StatusPillComponent {
  readonly texto = input.required<string>();
  readonly tono = input<TonoEtiqueta>('neutral');
}
