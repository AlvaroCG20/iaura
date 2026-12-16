import { ChangeDetectionStrategy, Component, DestroyRef, effect, inject, input, output, signal } from '@angular/core';
import { IconComponent } from '../ui/icon/icon';

/** «mm:ss», o «h:mm:ss» si pasa de una hora. */
export function formatearTiempo(segundos: number): string {
  const total = Math.max(0, Math.floor(segundos));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const dos = (n: number) => String(n).padStart(2, '0');
  return h > 0 ? `${h}:${dos(m)}:${dos(s)}` : `${dos(m)}:${dos(s)}`;
}

/** Momentos (en segundos restantes) en que se avisa a quien usa lector de pantalla. No se anuncia cada segundo. */
export const HITOS_SEGUNDOS = [600, 300, 60, 30, 10];

export function textoDeHito(segundos: number): string {
  return segundos >= 60 ? `Quedan ${Math.round(segundos / 60)} minutos.` : `Quedan ${segundos} segundos.`;
}

/**
 * Cuenta regresiva de un simulacro. Parte de los segundos que calcula el servidor desde la hora de término
 * (nunca desde el reloj del equipo) y cada vez que llega un valor nuevo se vuelve a sincronizar.
 */
@Component({
  selector: 'app-cuenta-regresiva',
  imports: [IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="reloj" [class.urgente]="restante() <= 300">
      <app-icon name="timer" [size]="18" />
      <span class="sr-only">Tiempo restante: </span>
      <time class="num" [attr.datetime]="'PT' + restante() + 'S'">{{ texto() }}</time>
    </div>
    <p class="sr-only" role="status" aria-live="polite">{{ anuncio() }}</p>
  `,
  styles: `
    :host { display: inline-flex; }
    .reloj { display: inline-flex; align-items: center; gap: var(--space-2xs); padding: var(--space-3xs) var(--space-xs); border: 1px solid var(--color-border-strong); border-radius: var(--radius-pill); background: var(--color-surface); font-weight: 650; font-size: 1rem; }
    .reloj.urgente { border-color: var(--color-warning); background: var(--color-warning-soft); color: var(--color-warning-ink); }
  `,
})
export class CuentaRegresivaComponent {
  /** Segundos que faltan según el servidor. */
  readonly segundos = input.required<number>();
  /** Se emite una sola vez, cuando el tiempo llega a cero. */
  readonly terminado = output<void>();

  protected readonly restante = signal(0);
  protected readonly anuncio = signal('');
  protected readonly texto = signal('00:00');

  private fin = 0;
  private hitoAnunciado = Infinity;
  private emitido = false;

  constructor() {
    effect(() => {
      this.fin = Date.now() + this.segundos() * 1000;
      this.emitido = false;
      this.actualizar();
    });
    const id = setInterval(() => this.actualizar(), 1000);
    inject(DestroyRef).onDestroy(() => clearInterval(id));
  }

  private actualizar(): void {
    const quedan = Math.max(0, Math.ceil((this.fin - Date.now()) / 1000));
    this.restante.set(quedan);
    this.texto.set(formatearTiempo(quedan));
    const hito = HITOS_SEGUNDOS.find(h => quedan <= h && h < this.hitoAnunciado);
    if (hito !== undefined && quedan > 0) {
      this.hitoAnunciado = hito;
      this.anuncio.set(textoDeHito(quedan));
    }
    if (quedan === 0 && !this.emitido) {
      this.emitido = true;
      this.anuncio.set('Se acabó el tiempo.');
      this.terminado.emit();
    }
  }
}
