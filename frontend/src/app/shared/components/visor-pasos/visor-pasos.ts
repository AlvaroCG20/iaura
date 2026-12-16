import { ChangeDetectionStrategy, Component, computed, effect, input, signal, untracked } from '@angular/core';
import { IconComponent } from '../../ui/icon/icon';
import { MathTextComponent } from '../math-text/math-text';

/**
 * Explicación paso a paso que se recorre de a un paso. Los pasos vienen ya validados (docente o borrador revisable);
 * este componente solo los presenta: nunca inventa ni reordena nada.
 */
@Component({
  selector: 'app-visor-pasos',
  imports: [MathTextComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (pasos().length) {
      <div class="visor" role="group" [attr.aria-label]="etiqueta()" tabindex="0" (keydown)="teclado($event)">
        <p class="contador" aria-live="polite">Paso {{ indice() + 1 }} de {{ pasos().length }}</p>
        <div class="paso"><app-math-text [text]="pasos()[indice()]" /></div>
        <div class="nav">
          <button type="button" class="btn btn-ghost btn-sm" [disabled]="indice() === 0" (click)="mover(-1)"><app-icon name="arrow-left" [size]="16" /> Anterior</button>
          <span class="puntos" aria-hidden="true">@for (p of pasos(); track $index) { <span class="punto" [class.activo]="$index === indice()" [class.hecho]="$index < indice()"></span> }</span>
          <button type="button" class="btn btn-secondary btn-sm" [disabled]="esUltimo()" (click)="mover(1)">Siguiente <app-icon name="arrow-right" [size]="16" /></button>
        </div>
      </div>
    }
  `,
  styles: `
    :host { display: block; }
    .visor { display: grid; gap: var(--space-xs); padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface-muted); }
    .visor:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
    .contador { margin: 0; color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 600; }
    .paso { min-height: 3.5rem; animation: entrar 160ms ease-out; }
    .nav { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--space-xs); }
    .puntos { display: inline-flex; gap: var(--space-3xs); }
    .punto { width: 0.5rem; height: 0.5rem; border-radius: var(--radius-pill); background: var(--color-border-strong); }
    .punto.hecho { background: var(--color-primary-soft); }
    .punto.activo { background: var(--color-primary); }
    @keyframes entrar { from { opacity: 0; transform: translateY(2px); } to { opacity: 1; transform: none; } }
    @media (prefers-reduced-motion: reduce) { .paso { animation: none; } }
  `,
})
export class VisorPasosComponent {
  readonly pasos = input.required<string[]>();
  readonly etiqueta = input('Paso a paso');

  protected readonly indice = signal(0);
  protected readonly esUltimo = computed(() => this.indice() >= this.pasos().length - 1);

  constructor() {
    // Si cambian los pasos (otra pregunta), se vuelve al primero.
    effect(() => { this.pasos(); untracked(() => this.indice.set(0)); });
  }

  protected mover(delta: number): void {
    this.indice.update(i => Math.min(Math.max(i + delta, 0), this.pasos().length - 1));
  }

  protected teclado(evento: KeyboardEvent): void {
    if (evento.key === 'ArrowRight') { this.mover(1); evento.preventDefault(); }
    else if (evento.key === 'ArrowLeft') { this.mover(-1); evento.preventDefault(); }
  }
}
