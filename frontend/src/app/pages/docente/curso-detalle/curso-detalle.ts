import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { SesionResumenDocente } from '../../../core/models/analitica.model';
import { AlumnoEnCurso, CursoDocente } from '../../../core/models/usuario.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { DocenteService } from '../../../core/services/docente.service';
import { formatearPorcentaje } from '../../../shared/charts/logro';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';
import { TabsComponent } from '../../../shared/ui/tabs/tabs';

const ORDEN_ESTADO: Record<string, number> = { En_Curso: 0, Programada: 1, Calculando: 2, Cerrada: 3 };

@Component({
  selector: 'app-curso-detalle',
  imports: [FormsModule, RouterLink, DatePipe, PageHeaderComponent, TabsComponent, StatusPillComponent,
    SkeletonComponent, ErrorStateComponent, EmptyStateComponent, ConfirmDialogComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="curso()?.nombre_curso ?? 'Curso'" [subtitulo]="curso() ? (curso()!.asignatura ?? 'Curso') + ' · ' + curso()!.anio : ''"
        [migajas]="[{ label: 'Mis cursos', link: '/docente/cursos' }, { label: curso()?.nombre_curso ?? 'Curso' }]" />

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar este curso." (reintentar)="cargar()" />
      } @else if (cargando()) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else {
        @if (accionError()) { <p class="aviso-error" role="alert">{{ accionError() }}</p> }
        <app-tabs etiqueta="Secciones del curso" idPrefix="curso" [items]="pestanas()" [(activa)]="pestana" />

        @if (pestana() === 'actividades') {
          <div id="curso-panel-actividades" role="tabpanel" aria-labelledby="curso-actividades" tabindex="0" class="panel">
            @if (sesiones().length) {
              <div class="tabla-marco">
                <table class="tabla tabla-apilada">
                  <caption class="sr-only">Actividades del curso</caption>
                  <thead><tr><th scope="col">Actividad</th><th scope="col">Fecha</th><th scope="col">Estado</th><th scope="col" class="num-col">Participaron</th><th scope="col" class="num-col">Logro promedio</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
                  <tbody>
                    @for (s of sesiones(); track s.id_sesion) {
                      <tr>
                        <th scope="row" class="nombre" data-etiqueta="Actividad">{{ s.nombre_actividad }}<span class="sala">Sala {{ s.codigo_sesion }}</span></th>
                        <td data-etiqueta="Fecha" class="num">{{ s.fecha_inicio | date: 'dd-MM-yyyy' }}</td>
                        <td data-etiqueta="Estado"><app-status-pill [texto]="estado(s.estado_sesion).texto" [tono]="estado(s.estado_sesion).tono" /></td>
                        <td data-etiqueta="Participaron" class="num-col num">{{ s.total_ingresaron }} de {{ s.total_matriculados }}</td>
                        <td data-etiqueta="Logro promedio" class="num-col num">{{ s.promedio_logro_si === null ? '—' : fmt(s.promedio_logro_si) }}</td>
                        <td data-etiqueta="" class="acciones">
                          <a class="btn btn-ghost btn-sm" [routerLink]="['/docente/sesiones', s.id_sesion]">{{ s.estado_sesion === 'Cerrada' ? 'Ver resultados' : 'Abrir' }}</a>
                          @if (s.estado_sesion === 'En_Curso') {
                            <button type="button" class="btn btn-secondary btn-sm" [disabled]="cerrando() === s.id_sesion" (click)="pedirCierre(s.id_sesion, s.nombre_actividad)">Cerrar actividad</button>
                          }
                        </td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            } @else {
              <app-empty-state titulo="Este curso aún no tiene actividades" descripcion="Cuando se cree una actividad para el curso aparecerá aquí." icono="clipboard-list" />
            }
          </div>
        } @else {
          <div id="curso-panel-estudiantes" role="tabpanel" aria-labelledby="curso-estudiantes" tabindex="0" class="panel">
            <div class="filtros">
              <label>Buscar estudiante<input class="field" type="search" [ngModel]="buscar()" (ngModelChange)="buscar.set($event)" placeholder="Nombre o número" /></label>
            </div>
            @if (alumnosFiltrados().length) {
              <div class="tabla-marco">
                <table class="tabla tabla-apilada">
                  <caption class="sr-only">Estudiantes matriculados en el curso</caption>
                  <thead><tr><th scope="col">Nombre</th><th scope="col">N.º de estudiante</th></tr></thead>
                  <tbody>
                    @for (a of alumnosFiltrados(); track a.id_usuario) {
                      <tr><th scope="row" class="nombre" data-etiqueta="Nombre">{{ a.nombre_usuario }}</th><td data-etiqueta="N.º de estudiante" class="num">{{ a.numero_estudiante }}</td></tr>
                    }
                  </tbody>
                </table>
              </div>
            } @else {
              <app-empty-state titulo="No hay estudiantes para mostrar" descripcion="Prueba con otra búsqueda." icono="search" />
            }
          </div>
        }
      }
    </div>

    <app-confirm-dialog [open]="!!pendiente()" title="¿Cerrar esta actividad?"
      [description]="'«' + (pendiente()?.nombre ?? '') + '» dejará de recibir respuestas y se calculará el análisis final. Esta acción no se puede deshacer.'"
      confirmLabel="Cerrar actividad" cancelLabel="Mantener abierta" (confirm)="confirmarCierre()" (cancel)="pendiente.set(null)" />
  `,
  styles: `
    .panel { margin-top: var(--space-m); }
    .aviso-error { margin: 0 0 var(--space-s); color: var(--color-danger-ink); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .sala { display: block; color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 400; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-3xs); }
  `,
})
export class CursoDetalleComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly docente = inject(DocenteService);
  private readonly api = inject(AnaliticaService);
  private readonly idCursoAnio = Number(this.route.snapshot.paramMap.get('id'));

  protected readonly curso = signal<CursoDocente | null>(null);
  protected readonly alumnos = signal<AlumnoEnCurso[]>([]);
  private readonly sesionesSinOrden = signal<SesionResumenDocente[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal(false);
  protected readonly accionError = signal('');
  protected readonly cerrando = signal<number | null>(null);
  protected readonly pendiente = signal<{ id: number; nombre: string } | null>(null);
  protected readonly pestana = signal('actividades');
  protected readonly buscar = signal('');

  protected readonly sesiones = computed(() =>
    [...this.sesionesSinOrden()].sort((a, b) => ORDEN_ESTADO[a.estado_sesion] - ORDEN_ESTADO[b.estado_sesion]));
  protected readonly pestanas = computed(() => [
    { id: 'actividades', label: 'Actividades', count: this.sesionesSinOrden().length },
    { id: 'estudiantes', label: 'Estudiantes', count: this.alumnos().length },
  ]);
  protected readonly alumnosFiltrados = computed(() => {
    const texto = this.buscar().toLocaleLowerCase('es');
    return this.alumnos().filter(a => `${a.nombre_usuario} ${a.numero_estudiante}`.toLocaleLowerCase('es').includes(texto));
  });

  protected readonly fmt = formatearPorcentaje;
  protected estado = (valor: string) => etiquetar('sesion', valor);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.cargando.set(true);
    this.error.set(false);
    forkJoin({
      cursos: this.docente.getCursos(),
      alumnos: this.docente.getAlumnosCurso(this.idCursoAnio),
      sesiones: this.api.getSesionesCurso(this.idCursoAnio),
    }).subscribe({
      next: ({ cursos, alumnos, sesiones }) => {
        this.curso.set(cursos.find(c => c.id_curso_anio === this.idCursoAnio) ?? null);
        this.alumnos.set(alumnos);
        this.sesionesSinOrden.set(sesiones);
        this.cargando.set(false);
      },
      error: () => {
        this.error.set(true);
        this.cargando.set(false);
      },
    });
  }

  protected pedirCierre(id: number, nombre: string): void {
    this.pendiente.set({ id, nombre });
  }

  protected confirmarCierre(): void {
    const p = this.pendiente();
    if (!p) return;
    this.pendiente.set(null);
    this.accionError.set('');
    this.cerrando.set(p.id);
    this.api.cerrarSesion(p.id).subscribe({
      next: () => {
        this.cerrando.set(null);
        this.cargar();
      },
      error: () => {
        this.accionError.set('No pudimos cerrar la actividad. Revisa tu conexión e inténtalo de nuevo.');
        this.cerrando.set(null);
      },
    });
  }
}
