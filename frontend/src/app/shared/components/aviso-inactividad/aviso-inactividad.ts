import { ChangeDetectionStrategy, Component, ElementRef, computed, effect, inject, viewChild } from '@angular/core';
import { AuthService } from '../../../core/services/auth.service';
import { SesionService } from '../../../core/services/sesion.service';

/** Aviso previo al cierre de sesión por inactividad. Diálogo nativo: foco atrapado y Escape incluidos. */
@Component({
  selector: 'app-aviso-inactividad',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <dialog #dialogo class="aviso" aria-labelledby="aviso-sesion-titulo" aria-describedby="aviso-sesion-texto" (cancel)="seguir($event)">
      <div class="cuerpo">
        <h2 id="aviso-sesion-titulo">¿Sigues ahí?</h2>
        <p id="aviso-sesion-texto">Tu sesión se cerrará por inactividad en <strong class="num">{{ tiempo() }}</strong>. Si quieres seguir, pulsa el botón.</p>
        <div class="acciones">
          <button type="button" class="btn btn-secondary" (click)="salir()">Cerrar sesión</button>
          <button type="button" class="btn btn-primary" autofocus (click)="seguir()">Seguir conectado</button>
        </div>
      </div>
    </dialog>
  `,
  styles: `
    .aviso { width: min(calc(100% - 2rem), 28rem); padding: 0; border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); color: var(--color-ink); box-shadow: var(--shadow-md); }
    .aviso::backdrop { background: var(--color-overlay); backdrop-filter: blur(2px); }
    .cuerpo { display: grid; gap: var(--space-xs); padding: var(--space-l); }
    h2, p { margin: 0; }
    h2 { font-size: var(--step-1); }
    p { color: var(--color-ink-muted); }
    .acciones { display: flex; justify-content: flex-end; gap: var(--space-xs); margin-top: var(--space-xs); }
    @media (max-width: 30rem) { .acciones { flex-direction: column-reverse; } .btn { width: 100%; } }
  `,
})
export class AvisoInactividadComponent {
  private readonly sesion = inject(SesionService);
  private readonly auth = inject(AuthService);
  private readonly dialogo = viewChild.required<ElementRef<HTMLDialogElement>>('dialogo');

  protected readonly tiempo = computed(() => {
    const s = this.sesion.avisoSegundos() ?? 0;
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  });

  constructor() {
    effect(() => {
      const hayAviso = this.sesion.avisoSegundos() !== null;
      const dialogo = this.dialogo().nativeElement;
      if (hayAviso && !dialogo.open) dialogo.showModal();
      if (!hayAviso && dialogo.open) dialogo.close();
    });
  }

  /** «Seguir conectado», o Escape: la persona está ahí, así que se reinicia el conteo y se cierra el aviso al instante. */
  protected seguir(evento?: Event): void {
    evento?.preventDefault();
    this.sesion.registrarActividad();
    this.sesion.revisar();
  }

  protected salir(): void {
    this.auth.logout();
  }
}
