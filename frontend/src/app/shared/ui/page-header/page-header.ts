import { ChangeDetectionStrategy, Component, computed, inject, input } from '@angular/core';
import { NavegacionService } from '../../../core/services/navegacion.service';
import { RouterLink } from '@angular/router';
import { IconComponent } from '../icon/icon';

export interface Migaja {
  label: string;
  link?: string | unknown[];
}

/** Encabezado de página: ruta de navegación, título (único h1), subtítulo y acciones. */
@Component({
  selector: 'app-page-header',
  imports: [RouterLink, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header class="page-header">
      @if (migajas().length) {
        <button type="button" class="volver" (click)="volver()"><app-icon name="arrow-left" [size]="16" /> Volver</button>
        <nav aria-label="Ruta de navegación">
          <ol>
            @for (m of migajas(); track $index; let ultimo = $last) {
              <li>
                @if (m.link && !ultimo) {
                  <a [routerLink]="m.link">{{ m.label }}</a>
                } @else {
                  <span [attr.aria-current]="ultimo ? 'page' : null">{{ m.label }}</span>
                }
                @if (!ultimo) { <app-icon name="chevron-right" [size]="14" /> }
              </li>
            }
          </ol>
        </nav>
      }
      <div class="fila">
        <div class="titulos">
          <h1>{{ titulo() }}</h1>
          @if (subtitulo()) { <p>{{ subtitulo() }}</p> }
        </div>
        <div class="acciones"><ng-content select="[acciones]" /></div>
      </div>
    </header>
  `,
  styles: `
    :host { display: block; }
    .page-header { display: grid; gap: var(--space-xs); margin-bottom: var(--space-m); }
    .volver { display: inline-flex; align-items: center; gap: var(--space-3xs); justify-self: start; min-height: 2.25rem; padding: 0 var(--space-xs) 0 var(--space-2xs); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); color: var(--color-ink); font: inherit; font-size: var(--step--1); font-weight: 600; cursor: pointer; }
    .volver:hover { border-color: var(--color-primary); color: var(--color-primary); }
    .volver:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
    ol { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3xs); margin: 0; padding: 0; list-style: none; font-size: var(--step--1); color: var(--color-ink-muted); }
    li { display: inline-flex; align-items: center; gap: var(--space-3xs); }
    a { color: var(--color-ink-muted); text-decoration: none; }
    a:hover { color: var(--color-primary); text-decoration: underline; }
    [aria-current="page"] { color: var(--color-ink); font-weight: 600; }
    .fila { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: var(--space-s); }
    h1 { font-size: var(--step-3); font-weight: 700; }
    p { margin: var(--space-3xs) 0 0; max-width: 60ch; color: var(--color-ink-muted); }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .acciones:empty { display: none; }
    @media (max-width: 40rem) { h1 { font-size: var(--step-2); } }
  `,
})
export class PageHeaderComponent {
  readonly titulo = input.required<string>();
  readonly subtitulo = input<string>('');
  readonly migajas = input<Migaja[]>([]);

  private readonly navegacion = inject(NavegacionService);
  /** Apartado superior: la última miga con enlace (por si no hay historial al que volver). */
  private readonly superior = computed(() => [...this.migajas()].reverse().find(m => m.link)?.link ?? null);
  protected volver(): void { this.navegacion.volver(this.superior()); }
}
