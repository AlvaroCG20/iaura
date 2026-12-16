import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, computed, effect, inject, input, output, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Subject, catchError, concatMap, of } from 'rxjs';
import { Refuerzo } from '../../../core/models/refuerzo.model';
import { RefuerzoService } from '../../../core/services/refuerzo.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { MathTextComponent } from '../../../shared/components/math-text/math-text';
import { CuentaRegresivaComponent } from '../../../shared/refuerzo/cuenta-regresiva';
import { CardComponent } from '../../../shared/ui/card/card';
import { IconComponent } from '../../../shared/ui/icon/icon';

const LETRAS = ['A', 'B', 'C', 'D'];
type Guardado = 'inactivo' | 'guardando' | 'guardado' | 'error';

/** Resolver una actividad de refuerzo: un ejercicio a la vez, con guardado automático y sin mostrar las respuestas. */
@Component({
  selector: 'app-refuerzo-resolver',
  imports: [CardComponent, MathTextComponent, ConfirmDialogComponent, CuentaRegresivaComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="barra">
      <p class="avance"><strong>Ejercicio {{ actual() }} de {{ total() }}</strong> · {{ respondidos() }} {{ respondidos() === 1 ? 'respondido' : 'respondidos' }}</p>
      <div class="barra-derecha">
        <span class="guardado" role="status" aria-live="polite">
          @switch (guardado()) {
            @case ('guardando') { Guardando… }
            @case ('guardado') { <app-icon name="check" [size]="14" /> Guardado }
            @case ('error') { <button type="button" class="btn btn-ghost btn-sm" (click)="reintentarGuardado()">No se pudo guardar. Reintentar</button> }
          }
        </span>
        @if (refuerzo().segundos_restantes !== null) { <app-cuenta-regresiva [segundos]="refuerzo().segundos_restantes!" (terminado)="tiempoTerminado()" /> }
      </div>
    </div>

    <nav class="navegador" aria-label="Ejercicios de la actividad">
      <ol>
        @for (e of ejercicios(); track e.numero) {
          <li>
            <button type="button" class="numero" [class.actual]="e.numero === actual()" [class.respondido]="respuesta(e.numero) !== null"
              [attr.aria-current]="e.numero === actual() ? 'step' : null" (click)="ir(e.numero)">
              {{ e.numero }}<span class="sr-only"> — {{ respuesta(e.numero) !== null ? 'respondido' : 'sin responder' }}</span>
            </button>
          </li>
        }
      </ol>
    </nav>

    @if (ejercicio(); as e) {
      <app-card>
        <article class="ejercicio" [attr.aria-labelledby]="'enunciado-' + e.numero">
          @if (e.tema) { <p class="tema">{{ e.tema }}</p> }
          <div id="enunciado-{{ e.numero }}" class="enunciado"><app-math-text [text]="e.enunciado" /></div>
          <fieldset class="alternativas">
            <legend class="sr-only">Alternativas del ejercicio {{ e.numero }}</legend>
            @for (a of e.alternativas; track $index) {
              <label class="alternativa" [class.elegida]="respuesta(e.numero) === $index">
                <input type="radio" [name]="'ejercicio-' + e.numero" [checked]="respuesta(e.numero) === $index" (change)="responder(e.numero, $index)" />
                <span class="letra" aria-hidden="true">{{ letra($index) }}</span>
                <span class="texto"><span class="sr-only">Alternativa {{ letra($index) }}: </span><app-math-text [text]="a" /></span>
              </label>
            }
          </fieldset>
          @if (respuesta(e.numero) !== null) {
            <button type="button" class="btn btn-ghost btn-sm limpiar" (click)="responder(e.numero, null)">Dejar sin responder</button>
          }
        </article>
      </app-card>
    }

    <div class="acciones">
      <button type="button" class="btn btn-secondary" [disabled]="actual() === 1" (click)="ir(actual() - 1)"><app-icon name="arrow-left" [size]="18" /> Anterior</button>
      @if (actual() < total()) {
        <button type="button" class="btn btn-primary" (click)="ir(actual() + 1)">Siguiente <app-icon name="arrow-right" [size]="18" /></button>
      }
      <button type="button" class="btn" [class.btn-primary]="actual() === total()" [class.btn-secondary]="actual() !== total()" [disabled]="finalizando()"
        (click)="confirmando.set(true)"><app-icon name="flag" [size]="18" /> Finalizar actividad</button>
    </div>
    @if (errorFinalizar()) { <p class="error" role="alert">No pudimos finalizar la actividad. Inténtalo de nuevo.</p> }

    <app-confirm-dialog [open]="confirmando()" variant="primary" title="¿Finalizar la actividad?" [description]="descripcionConfirmacion()"
      confirmLabel="Sí, finalizar" cancelLabel="Seguir resolviendo" (confirm)="finalizar()" (cancel)="confirmando.set(false)" />
  `,
  styles: `
    :host { display: grid; gap: var(--space-m); }
    .barra { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--space-s); }
    .barra p { margin: 0; }
    .barra-derecha { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-s); }
    .guardado { display: inline-flex; align-items: center; gap: var(--space-3xs); min-height: 1.5rem; color: var(--color-ink-muted); font-size: 0.875rem; }
    .navegador ol { display: flex; flex-wrap: wrap; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .numero { min-width: 2.5rem; min-height: 2.5rem; padding: 0 var(--space-2xs); border: 1px solid var(--color-border-strong); border-radius: var(--radius-control); background: var(--color-surface); color: var(--color-ink); font-weight: 600; }
    .numero.respondido { background: var(--color-primary-soft); border-color: var(--color-primary); color: var(--color-primary-ink); }
    .numero.actual { background: var(--color-primary); border-color: var(--color-primary); color: var(--color-on-primary); }
    .ejercicio { display: grid; gap: var(--space-s); }
    .tema { margin: 0; color: var(--color-ink-muted); font-size: 0.875rem; font-weight: 600; }
    .enunciado { font-size: var(--step-1); line-height: 1.7; }
    .alternativas { display: grid; gap: var(--space-xs); margin: 0; padding: 0; border: 0; min-width: 0; }
    .alternativa { display: flex; align-items: center; gap: var(--space-s); padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-border-strong); border-radius: var(--radius-control); background: var(--color-surface); cursor: pointer; min-height: 3rem; }
    .alternativa:hover { border-color: var(--color-primary); }
    .alternativa.elegida { border-color: var(--color-primary); background: var(--color-primary-soft); }
    .alternativa:has(input:focus-visible) { outline: 2px solid var(--color-focus); outline-offset: 2px; }
    .alternativa input { flex: none; width: 1.125rem; height: 1.125rem; accent-color: var(--color-primary); }
    .letra { flex: none; display: grid; place-items: center; width: 1.75rem; height: 1.75rem; border-radius: 50%; background: var(--color-surface-muted); font-size: 0.875rem; font-weight: 650; }
    .texto { min-width: 0; line-height: 1.7; }
    .limpiar { justify-self: start; }
    .acciones { display: flex; flex-wrap: wrap; justify-content: space-between; gap: var(--space-xs); }
    .error { margin: 0; color: var(--color-danger-ink); font-weight: 500; }
  `,
})
export class RefuerzoResolverComponent {
  private readonly api = inject(RefuerzoService);
  private readonly destroyRef = inject(DestroyRef);

  readonly refuerzo = input.required<Refuerzo>();
  /** La actividad cambió (por ejemplo, llegó el tiempo restante del servidor o se finalizó). */
  readonly actualizado = output<Refuerzo>();
  /** El servidor ya no admite respuestas (se acabó el tiempo o ya estaba finalizada): hay que volver a leerla. */
  readonly cerrada = output<void>();

  protected readonly actual = signal(1);
  protected readonly confirmando = signal(false);
  protected readonly finalizando = signal(false);
  protected readonly errorFinalizar = signal(false);
  protected readonly guardado = signal<Guardado>('inactivo');
  private readonly marcadas = signal<Map<number, number | null>>(new Map());
  private sembrado = false;
  private ultimoPendiente: { numero: number; alternativa: number | null } | null = null;
  private readonly cola = new Subject<{ numero: number; alternativa: number | null }>();

  protected readonly ejercicios = computed(() => this.refuerzo().ejercicios ?? []);
  protected readonly total = computed(() => this.ejercicios().length);
  protected readonly ejercicio = computed(() => this.ejercicios().find(e => e.numero === this.actual()) ?? null);
  protected readonly respondidos = computed(() => [...this.marcadas().values()].filter(v => v !== null).length);
  protected readonly descripcionConfirmacion = computed(() => {
    const sin = this.total() - this.respondidos();
    const base = 'Al finalizar verás la resolución de cada ejercicio y ya no podrás cambiar tus respuestas.';
    return sin > 0 ? `Te ${sin === 1 ? 'falta 1 ejercicio' : `faltan ${sin} ejercicios`} por responder. ${base}` : base;
  });

  constructor() {
    // Las respuestas ya guardadas se cargan una sola vez; después manda lo que el estudiante va marcando.
    effect(() => {
      if (this.sembrado) return;
      const mapa = new Map<number, number | null>();
      for (const e of this.ejercicios()) mapa.set(e.numero, e.respuesta_marcada);
      this.marcadas.set(mapa);
      this.sembrado = true;
    });
    // Se guarda de a una respuesta por vez y en orden, para que una lenta no pise a una más nueva.
    this.cola.pipe(
      concatMap(p => {
        this.guardado.set('guardando');
        return this.api.responder(this.refuerzo().id, p.numero, p.alternativa).pipe(
          catchError((e: HttpErrorResponse) => of(e)),
        );
      }),
      takeUntilDestroyed(this.destroyRef),
    ).subscribe(resultado => {
      if (resultado instanceof HttpErrorResponse) {
        if (resultado.status === 409) { this.cerrada.emit(); return; }
        this.guardado.set('error');
        return;
      }
      this.guardado.set('guardado');
      this.actualizado.emit(resultado);
    });
  }

  protected letra = (i: number) => LETRAS[i] ?? String(i + 1);
  protected respuesta = (numero: number) => this.marcadas().get(numero) ?? null;

  protected ir(numero: number): void {
    if (numero >= 1 && numero <= this.total()) this.actual.set(numero);
  }

  protected responder(numero: number, alternativa: number | null): void {
    this.marcadas.update(m => new Map(m).set(numero, alternativa));
    this.ultimoPendiente = { numero, alternativa };
    this.cola.next(this.ultimoPendiente);
  }

  protected reintentarGuardado(): void {
    if (this.ultimoPendiente) this.cola.next(this.ultimoPendiente);
  }

  protected tiempoTerminado(): void {
    this.cerrada.emit();
  }

  protected finalizar(): void {
    this.confirmando.set(false);
    this.finalizando.set(true);
    this.errorFinalizar.set(false);
    this.api.finalizar(this.refuerzo().id).subscribe({
      next: r => this.actualizado.emit(r),
      error: (e: HttpErrorResponse) => {
        this.finalizando.set(false);
        if (e.status === 409) this.cerrada.emit();
        else this.errorFinalizar.set(true);
      },
    });
  }
}
