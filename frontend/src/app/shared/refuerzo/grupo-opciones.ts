import { ChangeDetectionStrategy, Component, input, model } from '@angular/core';

export interface OpcionGrupo {
  valor: string | number;
  titulo: string;
  descripcion?: string;
  deshabilitada?: boolean;
  /** Por qué no se puede elegir; se muestra junto a la opción. */
  motivo?: string;
}

/** Grupo de opciones excluyentes (radios nativos) con una explicación breve de cada una. */
@Component({
  selector: 'app-grupo-opciones',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <fieldset class="grupo">
      <legend>{{ legend() }}</legend>
      @if (ayuda()) { <p class="ayuda">{{ ayuda() }}</p> }
      <div class="opciones">
        @for (o of opciones(); track o.valor) {
          <label class="opcion" [class.activa]="valor() === o.valor" [class.deshabilitada]="o.deshabilitada">
            <input type="radio" [name]="nombre()" [value]="o.valor" [checked]="valor() === o.valor"
              [disabled]="o.deshabilitada" (change)="valor.set(o.valor)" />
            <span class="texto">
              <strong>{{ o.titulo }}</strong>
              @if (o.descripcion) { <span class="descripcion">{{ o.descripcion }}</span> }
              @if (o.deshabilitada && o.motivo) { <span class="motivo">{{ o.motivo }}</span> }
            </span>
          </label>
        }
      </div>
    </fieldset>
  `,
  styles: `
    :host { display: block; }
    .grupo { margin: 0; padding: 0; border: 0; min-width: 0; }
    legend { padding: 0; font-size: var(--step-0); font-weight: 650; }
    .ayuda { margin: var(--space-3xs) 0 0; color: var(--color-ink-muted); font-size: 0.875rem; }
    .opciones { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(14rem, 100%), 1fr)); gap: var(--space-xs); margin-top: var(--space-xs); }
    .opcion { display: flex; align-items: flex-start; gap: var(--space-xs); padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-border-strong); border-radius: var(--radius-control); background: var(--color-surface); cursor: pointer; }
    .opcion:hover:not(.deshabilitada) { border-color: var(--color-primary); }
    .opcion.activa { border-color: var(--color-primary); background: var(--color-primary-soft); }
    .opcion.deshabilitada { cursor: not-allowed; background: var(--color-surface-muted); color: var(--color-ink-muted); }
    .opcion:has(input:focus-visible) { outline: 2px solid var(--color-focus); outline-offset: 2px; }
    input { flex: none; width: 1.125rem; height: 1.125rem; margin-top: 0.2rem; accent-color: var(--color-primary); }
    .texto { display: grid; gap: var(--space-3xs); }
    .descripcion { color: var(--color-ink-muted); font-size: 0.875rem; }
    .motivo { color: var(--color-warning-ink); font-size: 0.8125rem; }
  `,
})
export class GrupoOpcionesComponent {
  readonly legend = input.required<string>();
  readonly nombre = input.required<string>();
  readonly opciones = input.required<OpcionGrupo[]>();
  readonly ayuda = input('');
  readonly valor = model.required<string | number>();
}
