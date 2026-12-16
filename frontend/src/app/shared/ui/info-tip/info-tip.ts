import { ChangeDetectionStrategy, Component, input, signal } from '@angular/core';
import { IconComponent } from '../icon/icon';

/** Ícono "i" que explica con una frase cómo se calcula o qué representa un indicador. */
@Component({
  selector: 'app-info-tip',
  imports: [IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(focusout)': 'abierto.set(false)', '(keydown.escape)': 'abierto.set(false)' },
  template: `
    <button type="button" class="tip" [attr.aria-expanded]="abierto()" [attr.aria-label]="'Más información: ' + etiqueta()" (click)="abierto.set(!abierto())">
      <app-icon name="info" [size]="16" />
    </button>
    @if (abierto()) { <span class="globo" role="note">{{ texto() }}</span> }
  `,
  styles: `
    :host { position: relative; display: inline-flex; }
    .tip { display: inline-grid; place-items: center; width: 1.5rem; height: 1.5rem; padding: 0; border: 0; border-radius: var(--radius-pill); background: transparent; color: var(--color-ink-muted); }
    .tip:hover, .tip[aria-expanded="true"] { background: var(--color-primary-soft); color: var(--color-primary); }
    .globo { position: absolute; z-index: 20; top: calc(100% + 0.25rem); left: 50%; width: max-content; max-width: min(18rem, 80vw); transform: translateX(-50%); padding: var(--space-xs); border-radius: var(--radius-control); background: var(--color-nav); color: var(--color-on-primary); box-shadow: var(--shadow-md); font-size: var(--step--1); font-weight: 400; line-height: 1.45; text-align: left; }
    @media (max-width: 30rem) { .globo { left: auto; right: 0; transform: none; } }
  `,
})
export class InfoTipComponent {
  readonly texto = input.required<string>();
  readonly etiqueta = input('este indicador');
  readonly abierto = signal(false);
}
