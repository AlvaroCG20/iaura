import { ChangeDetectionStrategy, Component, ElementRef, computed, input, model, viewChildren } from '@angular/core';

export interface TabItem {
  id: string;
  label: string;
  count?: number | null;
}

/**
 * Lista de pestañas ARIA con teclado (flechas, Inicio, Fin) y tabulación móvil.
 * El contenido lo pinta la página: cada panel debe llevar role="tabpanel", id `${idPrefix}-panel-${id}`
 * y aria-labelledby `${idPrefix}-${id}`.
 */
@Component({
  selector: 'app-tabs',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="lista" role="tablist" [attr.aria-label]="etiqueta()" (keydown)="alTeclear($event)">
      @for (t of items(); track t.id) {
        <button #tab type="button" role="tab" [id]="idPrefix() + '-' + t.id" [class.activa]="t.id === activa()"
          [attr.aria-selected]="t.id === activa()" [attr.aria-controls]="idPrefix() + '-panel-' + t.id"
          [tabindex]="t.id === activa() ? 0 : -1" (click)="activa.set(t.id)">
          {{ t.label }}
          @if (t.count != null) { <span class="conteo num">{{ t.count }}</span> }
        </button>
      }
    </div>
  `,
  styles: `
    :host { display: block; }
    .lista { display: flex; gap: var(--space-3xs); overflow-x: auto; border-bottom: 1px solid var(--color-border); scrollbar-width: thin; }
    button { position: relative; flex: none; min-height: 2.75rem; padding: var(--space-2xs) var(--space-s); border: 0; border-radius: var(--radius-control) var(--radius-control) 0 0; background: transparent; color: var(--color-ink-muted); font-size: 0.9375rem; font-weight: 600; white-space: nowrap; transition: color var(--dur-fast) var(--ease), background var(--dur-fast) var(--ease); }
    button:hover { background: var(--color-surface-muted); color: var(--color-ink); }
    button.activa { color: var(--color-primary); }
    button.activa::after { content: ''; position: absolute; inset: auto 0 -1px; height: 2px; background: var(--color-primary); }
    .conteo { display: inline-grid; min-width: 1.4rem; height: 1.4rem; margin-left: var(--space-3xs); padding-inline: 0.35rem; place-items: center; border-radius: var(--radius-pill); background: var(--color-surface-muted); color: var(--color-ink-muted); font-size: 0.75rem; }
    .activa .conteo { background: var(--color-primary-soft); color: var(--color-primary-ink); }
  `,
})
export class TabsComponent {
  readonly items = input.required<TabItem[]>();
  readonly etiqueta = input.required<string>();
  readonly idPrefix = input('tab');
  readonly activa = model.required<string>();

  private readonly botones = viewChildren<ElementRef<HTMLButtonElement>>('tab');
  private readonly ids = computed(() => this.items().map(i => i.id));

  alTeclear(evento: KeyboardEvent): void {
    const ids = this.ids();
    const actual = ids.indexOf(this.activa());
    const ultimo = ids.length - 1;
    const destino = {
      ArrowRight: actual >= ultimo ? 0 : actual + 1,
      ArrowLeft: actual <= 0 ? ultimo : actual - 1,
      Home: 0,
      End: ultimo,
    }[evento.key];
    if (destino === undefined) return;
    evento.preventDefault();
    this.activa.set(ids[destino]);
    this.botones()[destino]?.nativeElement.focus();
  }
}
