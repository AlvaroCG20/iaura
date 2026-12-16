import { Injectable, computed, inject, signal } from '@angular/core';
import { Subscription } from 'rxjs';
import { AlumnoSesionItem, AnaliticaCurso } from '../../../core/models/analitica.model';
import { ExploracionCurricular } from '../../../core/models/exploracion.model';
import { AnaliticaService } from '../../../core/services/analitica.service';

export type EstadoResultados = 'cargando' | 'listo' | 'en_curso' | 'programada' | 'error';

/**
 * Estado compartido de la pantalla de resultados de una actividad. Se carga una vez y todas las
 * pestañas lo leen: cambiar la población (todos / solo recorrido completo) o el umbral recarga solo lo necesario.
 */
@Injectable()
export class ActividadResultadosStore {
  private readonly api = inject(AnaliticaService);
  private peticiones: Subscription[] = [];

  readonly idSesion = signal(0);
  readonly incluirNoFinalizados = signal(true);
  readonly umbral = signal(50);

  readonly estado = signal<EstadoResultados>('cargando');
  readonly curso = signal<AnaliticaCurso | null>(null);
  readonly exploracion = signal<ExploracionCurricular | null>(null);
  readonly exploracionConError = signal(false);
  readonly cargandoExploracion = signal(false);
  readonly alumnos = signal<AlumnoSesionItem[]>([]);
  readonly cerrando = signal(false);
  readonly errorCierre = signal(false);

  readonly oasPorReforzar = computed(() =>
    (this.exploracion()?.oas ?? []).filter(o => o.logro !== null && o.logro < this.umbral()));
  readonly estudiantesPrioridadAlta = computed(() =>
    (this.exploracion()?.estudiantes ?? []).filter(e => e.prioridad === 'alta'));

  iniciar(idSesion: number): void {
    this.idSesion.set(idSesion);
    this.cargar();
  }

  cambiarPoblacion(incluir: boolean): void {
    if (this.incluirNoFinalizados() === incluir) return;
    this.incluirNoFinalizados.set(incluir);
    this.cargar();
  }

  /** Vuelve a leer el curso sin mostrar la pantalla de carga; se usa al terminar de generar recomendaciones con IA. */
  recargarCurso(): void {
    this.peticiones.push(
      this.api.getAnaliticaCurso(this.idSesion(), this.incluirNoFinalizados()).subscribe({
        next: curso => this.curso.set(curso),
      }),
    );
  }

  cambiarUmbral(umbral: number): void {
    if (this.umbral() === umbral) return;
    this.umbral.set(umbral);
    this.cargarExploracion();
  }

  cargar(): void {
    this.cancelar();
    this.estado.set('cargando');
    this.peticiones.push(
      this.api.getAnaliticaCurso(this.idSesion(), this.incluirNoFinalizados()).subscribe({
        next: curso => {
          this.curso.set(curso);
          this.estado.set('listo');
          this.cargarExploracion();
        },
        error: err => this.estado.set(err.status !== 409 ? 'error' : String(err.error?.detail ?? '').includes('programada') ? 'programada' : 'en_curso'),
      }),
      this.api.getAlumnosSesion(this.idSesion()).subscribe({ next: lista => this.alumnos.set(lista) }),
    );
  }

  cargarExploracion(): void {
    this.cargandoExploracion.set(true);
    this.exploracionConError.set(false);
    this.peticiones.push(
      this.api.getExploracion(this.idSesion(), this.incluirNoFinalizados(), this.umbral()).subscribe({
        next: datos => {
          this.exploracion.set(datos);
          this.cargandoExploracion.set(false);
        },
        error: () => {
          this.exploracionConError.set(true);
          this.cargandoExploracion.set(false);
        },
      }),
    );
  }

  cerrarActividad(): void {
    this.cerrando.set(true);
    this.errorCierre.set(false);
    this.api.cerrarSesion(this.idSesion()).subscribe({
      next: () => {
        this.cerrando.set(false);
        this.cargar();
      },
      error: () => {
        this.cerrando.set(false);
        this.errorCierre.set(true);
      },
    });
  }

  cancelar(): void {
    this.peticiones.forEach(p => p.unsubscribe());
    this.peticiones = [];
  }
}
