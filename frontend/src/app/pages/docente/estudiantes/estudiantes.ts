import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { forkJoin, map, of, switchMap } from 'rxjs';
import { ActividadEstudiante } from '../../../core/models/analitica.model';
import { AlumnoEnCurso, CursoDocente } from '../../../core/models/usuario.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { DocenteService } from '../../../core/services/docente.service';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { formatearPorcentaje } from '../../../shared/charts/logro';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

interface EstudianteCurso extends AlumnoEnCurso {
  id_curso_anio: number;
  nombre_curso: string;
}

type Historial = { estado: 'cargando' | 'error' | 'listo'; filas: ActividadEstudiante[] };

@Component({
  selector: 'app-docente-estudiantes',
  imports: [FormsModule, RouterLink, DatePipe, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Estudiantes" subtitulo="Todos los estudiantes de tus cursos. Abre uno para ver sus actividades." />

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar los estudiantes de tus cursos." (reintentar)="cargar()" />
      } @else if (estudiantes() === null) {
        <app-skeleton variante="row" [cantidad]="6" />
      } @else {
        <div class="filtros">
          <label>Buscar<input class="field" type="search" [ngModel]="buscar()" (ngModelChange)="buscar.set($event)" placeholder="Nombre o número" /></label>
          <label>Curso
            <select class="field" [ngModel]="curso()" (ngModelChange)="curso.set($event)">
              <option value="">Todos los cursos</option>
              @for (c of cursos(); track c) { <option [value]="c">{{ c }}</option> }
            </select>
          </label>
        </div>

        @if (filtrados().length) {
          <p class="conteo" aria-live="polite">{{ filtrados().length }} {{ filtrados().length === 1 ? 'estudiante' : 'estudiantes' }}</p>
          <div class="tabla-marco">
            <table class="tabla">
              <caption class="sr-only">Estudiantes de tus cursos</caption>
              <thead><tr><th scope="col">Nombre</th><th scope="col">N.º de estudiante</th><th scope="col">Curso</th><th scope="col"><span class="sr-only">Actividades</span></th></tr></thead>
              <tbody>
                @for (e of filtrados(); track e.id_usuario + '-' + e.id_curso_anio) {
                  <tr>
                    <th scope="row" class="nombre">{{ e.nombre_usuario }}</th>
                    <td class="num">{{ e.numero_estudiante }}</td>
                    <td>{{ e.nombre_curso }}</td>
                    <td class="derecha">
                      <button type="button" class="btn btn-ghost btn-sm" [attr.aria-expanded]="abierto() === e.id_usuario" (click)="alternar(e.id_usuario)">
                        {{ abierto() === e.id_usuario ? 'Ocultar actividades' : 'Ver actividades' }}
                        <app-icon [name]="abierto() === e.id_usuario ? 'chevron-down' : 'chevron-right'" [size]="14" />
                      </button>
                    </td>
                  </tr>
                  @if (abierto() === e.id_usuario) {
                    <tr class="historial"><td colspan="4">
                      @switch (historial().get(e.id_usuario)?.estado) {
                        @case ('error') { <p class="aviso">No pudimos cargar sus actividades. <button type="button" class="btn btn-ghost btn-sm" (click)="cargarHistorial(e.id_usuario)">Volver a intentar</button></p> }
                        @case ('listo') {
                          @if (historial().get(e.id_usuario)!.filas.length) {
                            <ul class="actividades">
                              @for (a of historial().get(e.id_usuario)!.filas; track a.id_participacion) {
                                <li>
                                  <span class="titulo"><strong>{{ a.nombre_actividad }}</strong><span class="meta">{{ a.nombre_curso }} · {{ a.fecha_inicio | date: 'dd-MM-yyyy' }}</span></span>
                                  @if (a.resultados_disponibles) {
                                    <app-status-pill [texto]="a.porcentaje_logro === null ? 'Sin resultado' : fmt(a.porcentaje_logro)" [tono]="a.nivel_logro ? nivel(a.nivel_logro).tono : 'neutral'" />
                                    @if (a.finalizo) { <a class="btn btn-ghost btn-sm" [routerLink]="['/docente/sesiones', a.id_sesion, 'alumnos', e.id_usuario]">Ver informe</a> }
                                  } @else {
                                    <app-status-pill texto="Resultados al cerrar la actividad" tono="neutral" />
                                  }
                                </li>
                              }
                            </ul>
                          } @else { <p class="aviso">Este estudiante aún no participa en ninguna actividad.</p> }
                        }
                        @default { <app-skeleton variante="row" /> }
                      }
                    </td></tr>
                  }
                }
              </tbody>
            </table>
          </div>
        } @else {
          <app-empty-state titulo="No hay estudiantes para mostrar" descripcion="Prueba con otra búsqueda o curso." icono="users" />
        }
      }
    </div>
  `,
  styles: `
    .conteo { margin: 0 0 var(--space-2xs); color: var(--color-ink-muted); font-size: var(--step--1); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .derecha { text-align: right; }
    .historial td { padding: var(--space-xs) var(--space-m); background: var(--color-surface-muted); }
    .actividades { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .actividades li { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--space-xs); }
    .titulo { display: grid; }
    .meta { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .aviso { margin: 0; color: var(--color-ink-muted); }
  `,
})
export class DocenteEstudiantesComponent {
  private readonly docente = inject(DocenteService);
  private readonly api = inject(AnaliticaService);

  protected readonly estudiantes = signal<EstudianteCurso[] | null>(null);
  protected readonly error = signal(false);
  protected readonly buscar = signal('');
  protected readonly curso = signal('');
  protected readonly abierto = signal<number | null>(null);
  protected readonly historial = signal<ReadonlyMap<number, Historial>>(new Map());

  protected readonly cursos = computed(() => [...new Set((this.estudiantes() ?? []).map(e => e.nombre_curso))].sort((a, b) => a.localeCompare(b, 'es')));
  protected readonly filtrados = computed(() => {
    const texto = this.buscar().toLocaleLowerCase('es');
    return (this.estudiantes() ?? []).filter(e =>
      (!this.curso() || e.nombre_curso === this.curso()) &&
      `${e.nombre_usuario} ${e.numero_estudiante}`.toLocaleLowerCase('es').includes(texto));
  });

  protected readonly fmt = formatearPorcentaje;
  protected nivel = (valor: string) => etiquetar('nivel', valor);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.docente.getCursos().pipe(
      switchMap(cursos => cursos.length ? forkJoin(cursos.map(c => this.cargarCurso(c))) : of([] as EstudianteCurso[][])),
    ).subscribe({
      next: grupos => this.estudiantes.set(grupos.flat().sort((a, b) => a.nombre_usuario.localeCompare(b.nombre_usuario, 'es'))),
      error: () => this.error.set(true),
    });
  }

  private cargarCurso(curso: CursoDocente) {
    return this.docente.getAlumnosCurso(curso.id_curso_anio).pipe(
      map(alumnos => alumnos.map(a => ({ ...a, id_curso_anio: curso.id_curso_anio, nombre_curso: curso.nombre_curso }))),
    );
  }

  protected alternar(id: number): void {
    if (this.abierto() === id) {
      this.abierto.set(null);
      return;
    }
    this.abierto.set(id);
    if (this.historial().get(id)?.estado !== 'listo') this.cargarHistorial(id);
  }

  protected cargarHistorial(id: number): void {
    this.guardar(id, { estado: 'cargando', filas: [] });
    this.api.getActividadesEstudiante(id).subscribe({
      next: filas => this.guardar(id, { estado: 'listo', filas }),
      error: () => this.guardar(id, { estado: 'error', filas: [] }),
    });
  }

  private guardar(id: number, valor: Historial): void {
    this.historial.set(new Map(this.historial()).set(id, valor));
  }
}
