import { ChangeDetectionStrategy, Component, DestroyRef, OnInit, effect, inject, input, output, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Subscription, interval, switchMap } from 'rxjs';
import { EstadoRecomendaciones } from '../../core/models/ia.model';
import { IaService } from '../../core/services/ia.service';
import { PermisosService } from '../../core/services/permisos.service';
import { SesionService } from '../../core/services/sesion.service';
import { IconComponent } from '../ui/icon/icon';

const CADA_MS = 3000;

/**
 * Botón y avance de la generación de recomendaciones con IA. Solo lo ve el usuario autorizado;
 * el trabajo corre en segundo plano en el servidor y aquí solo se consulta su avance.
 */
@Component({
  selector: 'app-generar-recomendaciones',
  imports: [IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (autorizado) {
      <div class="control">
        @if (generando()) {
          <div class="avance" role="status" aria-live="polite">
            <span>{{ textoAvance() }}</span>
            <progress [max]="trabajo()?.total || 1" [value]="trabajo()?.procesados || 0" aria-label="Avance de la generación"></progress>
          </div>
        } @else {
          <button type="button" class="btn btn-secondary btn-sm" (click)="generar()">
            <app-icon name="sparkles" [size]="16" /> {{ hayDatos() ? 'Regenerar con IA' : 'Generar con IA' }}
          </button>
          @if (error()) {
            <span class="error" role="alert">No se pudo generar. Puedes volver a intentarlo.</span>
          } @else if (parcial()) {
            <span class="aviso" role="status">{{ parcial() }}</span>
          }
        }
      </div>
    }
  `,
  styles: `
    :host { display: inline-flex; }
    .control { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-xs); }
    .avance { display: grid; gap: var(--space-3xs); min-width: 13rem; color: var(--color-ink-muted); font-size: 0.8125rem; }
    progress { width: 100%; height: 0.5rem; accent-color: var(--color-primary); }
    .error { color: var(--color-danger-ink); font-size: 0.8125rem; font-weight: 500; }
    .aviso { color: var(--color-warning-ink); font-size: 0.8125rem; }
  `,
})
export class GenerarRecomendacionesComponent implements OnInit {
  private readonly ia = inject(IaService);
  private readonly destroyRef = inject(DestroyRef);

  readonly idSesion = input.required<number>();
  /** Si ya hay recomendaciones generadas, el botón pasa a "Regenerar". */
  readonly hayDatos = input(false);
  /** Se emite cuando termina una generación, para que la pantalla vuelva a leer los resultados. */
  readonly generado = output<void>();

  protected readonly autorizado = inject(PermisosService).puedeContextualizarSync();
  protected readonly trabajo = signal<EstadoRecomendaciones | null>(null);
  protected readonly generando = signal(false);
  protected readonly error = signal(false);
  protected readonly parcial = signal('');
  private sondeo: Subscription | null = null;
  private readonly sesion = inject(SesionService);

  /** Una generación con IA tarda varios minutos: mientras corre, la sesión no se cierra por inactividad. */
  private readonly mantenerSesion = effect(onCleanup => {
    if (this.generando()) onCleanup(this.sesion.mantenerActiva());
  });

  ngOnInit(): void {
    if (!this.autorizado) return;
    // Si había una generación en curso (por ejemplo, tras recargar la página), se retoma su seguimiento.
    this.ia.estadoRecomendaciones(this.idSesion()).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: t => { if (t?.estado === 'en_progreso') this.seguir(t); },
    });
  }

  protected textoAvance(): string {
    const t = this.trabajo();
    return t && t.total > 0 ? `Redactando recomendaciones: ${t.procesados} de ${t.total}` : 'Preparando los resultados…';
  }

  protected generar(): void {
    this.error.set(false);
    this.parcial.set('');
    this.ia.generarRecomendaciones(this.idSesion()).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: t => this.seguir(t),
      error: () => this.error.set(true),
    });
  }

  private seguir(inicial: EstadoRecomendaciones): void {
    this.sondeo?.unsubscribe();
    this.trabajo.set(inicial);
    this.generando.set(true);
    this.sondeo = interval(CADA_MS).pipe(
      switchMap(() => this.ia.estadoRecomendaciones(this.idSesion())),
      takeUntilDestroyed(this.destroyRef),
    ).subscribe({
      next: t => {
        if (!t) return;
        this.trabajo.set(t);
        if (t.estado === 'en_progreso') return;
        this.terminar(t);
      },
      error: () => this.terminar(null),
    });
  }

  private terminar(t: EstadoRecomendaciones | null): void {
    this.sondeo?.unsubscribe();
    this.generando.set(false);
    if (!t || t.estado === 'error') {
      this.error.set(true);
      return;
    }
    if (t.fallidos > 0) this.parcial.set(`${t.fallidos} de ${t.total} no se pudieron generar; se muestran las reglas en su lugar.`);
    this.generado.emit();
  }
}
