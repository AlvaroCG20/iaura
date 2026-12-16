import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { LucideDynamicIcon } from '@lucide/angular';
import { NombreIcono } from './iconos';

/** Ícono lineal decorativo. Si el ícono transmite información, acompañarlo siempre de texto. */
@Component({
  selector: 'app-icon',
  imports: [LucideDynamicIcon],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `<svg [lucideIcon]="name()" [size]="size()" [strokeWidth]="1.75" aria-hidden="true" focusable="false"></svg>`,
  styles: `:host { display: inline-flex; flex: none; line-height: 0; }`,
})
export class IconComponent {
  readonly name = input.required<NombreIcono>();
  readonly size = input(20);
}
