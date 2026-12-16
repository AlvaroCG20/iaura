import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { forkJoin } from 'rxjs';
import { AlumnoSesionItem, SesionResumenDocente } from '../../../core/models/analitica.model';
import {
  ETIQUETA_TIPO_REPORTE, FormatoReporte, HistorialReporte, SolicitudReporte, TipoReporte,
} from '../../../core/models/reportes.model';
import { CursoDocente } from '../../../core/models/usuario.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { DocenteService } from '../../../core/services/docente.service';
import { ReportesService } from '../../../core/services/reportes.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { GrupoOpcionesComponent, OpcionGrupo } from '../../../shared/refuerzo/grupo-opciones';
import { CardComponent } from '../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

const TIPOS: OpcionGrupo[] = [
  { valor: 'informe_actividad', titulo: 'Informe de actividad', descripcion: 'Resultados completos de una actividad cerrada: logro, objetivos, preguntas y estudiantes.' },
  { valor: 'informe_estudiante', titulo: 'Informe individual', descripcion: 'Un estudiante en una actividad: fortalezas, objetivos por repasar y detalle de sus respuestas.' },
  { valor: 'planilla_curso', titulo: 'Planilla del curso', descripcion: 'El logro de todos los estudiantes del curso en cada actividad cerrada, lista para Excel.' },
];
const FORMATOS: OpcionGrupo[] = [
  { valor: 'pdf', titulo: 'PDF', descripcion: 'Para leer, imprimir o entregar.' },
  { valor: 'xlsx', titulo: 'Excel', descripcion: 'Para analizar los datos o archivarlos en una planilla.' },
];

/** Reportes descargables: se elige qué, de qué y en qué formato, y se descarga. Solo actividades cerradas. */
@Component({
  selector: 'app-docente-reportes',
  imports: [DatePipe, PageHeaderComponent, CardComponent, GrupoOpcionesComponent, ConfirmDialogComponent, EmptyStateComponent,
    ErrorStateComponent, SkeletonComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Reportes" subtitulo="Descarga los resultados de tus cursos y actividades para entregarlos, archivarlos o analizarlos." />

      @if (errorCarga()) {
        <app-error-state mensaje="No pudimos cargar tus cursos." (reintentar)="cargarCursos()" />
      } @else if (cursos() === null) {
        <app-skeleton variante="row" [cantidad]="3" />
      } @else if (cursos()!.length === 0) {
        <app-empty-state titulo="Aún no tienes cursos asignados" descripcion="Cuando tengas cursos y actividades cerradas podrás descargar sus reportes aquí." icono="file-bar-chart" />
      } @else {
        <form class="formulario" (submit)="pedir($event)" novalidate>
          <app-card titulo="1. ¿Qué reporte quieres?">
            <app-grupo-opciones legend="Tipo de reporte" nombre="tipo" [opciones]="tipos" [(valor)]="tipo" />
          </app-card>

          <app-card titulo="2. ¿De qué?" descripcion="Solo aparecen actividades ya cerradas: las abiertas aún no tienen análisis final.">
            <div class="campos">
              <label class="campo">Curso
                <select class="field" (change)="elegirCurso($any($event.target).value)">
                  @for (c of cursos(); track c.id_curso_anio) {
                    <option [value]="c.id_curso_anio" [selected]="c.id_curso_anio === cursoId()">{{ c.nombre_curso }} · {{ c.anio }}</option>
                  }
                </select>
              </label>

              @if (tipo() !== 'planilla_curso') {
                <label class="campo">Actividad
                  @if (sesiones() === null) { <span class="tenue">Cargando actividades…</span> }
                  @else if (sesiones()!.length === 0) { <span class="tenue">Este curso aún no tiene actividades cerradas.</span> }
                  @else {
                    <select class="field" (change)="elegirSesion($any($event.target).value)">
                      <option value="" [selected]="sesionId() === null">Elige una actividad</option>
                      @for (s of sesiones(); track s.id_sesion) {
                        <option [value]="s.id_sesion" [selected]="s.id_sesion === sesionId()">{{ s.nombre_actividad }} · {{ s.fecha_inicio | date: 'dd-MM-yyyy' }}</option>
                      }
                    </select>
                  }
                </label>
              }

              @if (tipo() === 'informe_estudiante' && sesionId() !== null) {
                <label class="campo">Estudiante
                  @if (alumnos() === null) { <span class="tenue">Cargando estudiantes…</span> }
                  @else if (alumnos()!.length === 0) { <span class="tenue">Nadie envió esta actividad.</span> }
                  @else {
                    <select class="field" (change)="elegirAlumno($any($event.target).value)">
                      <option value="" [selected]="usuarioId() === null">Elige un estudiante</option>
                      @for (a of alumnos(); track a.id_usuario) {
                        <option [value]="a.id_usuario" [selected]="a.id_usuario === usuarioId()">{{ a.nombre_usuario }}</option>
                      }
                    </select>
                  }
                </label>
              }
            </div>
          </app-card>

          <app-card titulo="3. Formato y opciones">
            <div class="bloque">
              <app-grupo-opciones legend="Formato de descarga" nombre="formato" [opciones]="formatos" [(valor)]="formato" />
              <fieldset class="casillas">
                <legend>Qué incluir</legend>
                <label class="casilla"><input type="checkbox" [checked]="incluirNumero()" (change)="incluirNumero.set(!incluirNumero())" />
                  <span><strong>Incluir el número de estudiante</strong><span class="descripcion">Los nombres siempre se incluyen. El número solo si lo marcas.</span></span></label>
                @if (tipo() !== 'planilla_curso') {
                  <label class="casilla"><input type="checkbox" [checked]="incluirIa()" (change)="incluirIa.set(!incluirIa())" />
                    <span><strong>Incluir las recomendaciones generadas con IA</strong><span class="descripcion">Solo si ya las generaste. Aparecen rotuladas como generadas con IA.</span></span></label>
                }
                @if (tipo() === 'informe_actividad') {
                  <label class="casilla"><input type="checkbox" [checked]="soloCompleto()" (change)="soloCompleto.set(!soloCompleto())" />
                    <span><strong>Solo quienes descubrieron todas las preguntas</strong><span class="descripcion">Por defecto se incluye a todos los que enviaron la actividad.</span></span></label>
                }
              </fieldset>
            </div>
          </app-card>

          @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
          <div class="acciones">
            <button type="submit" class="btn btn-primary" [disabled]="!valido() || generando()" [attr.aria-busy]="generando()">
              <app-icon name="download" [size]="18" /> {{ generando() ? 'Generando…' : 'Descargar reporte' }}
            </button>
          </div>
          @if (generando()) { <p class="estado" role="status">Estamos preparando tu reporte. Puede tardar unos segundos.</p> }
        </form>

        <app-card titulo="Reportes recientes" descripcion="Se muestran los últimos 20. No se guardan los archivos: al volver a generarlos tendrás los datos al día.">
          @if (historial() === null) {
            <app-skeleton variante="row" [cantidad]="2" />
          } @else if (historial()!.length === 0) {
            <p class="tenue">Cuando descargues un reporte aparecerá aquí.</p>
          } @else {
            <ul class="historial">
              @for (h of historial(); track h.id) {
                <li>
                  <span class="titulo"><strong>{{ etiquetaTipo(h.tipo) }}</strong><span class="descripcion">{{ h.titulo }}</span></span>
                  <span class="meta">{{ h.formato === 'pdf' ? 'PDF' : 'Excel' }} · {{ h.creado_en | date: 'dd-MM-yyyy HH:mm' }}</span>
                  <button type="button" class="btn btn-ghost btn-sm" [disabled]="generando()" (click)="volverAGenerar(h)">Volver a generar</button>
                </li>
              }
            </ul>
          }
        </app-card>

        <app-confirm-dialog [open]="pendiente() !== null" variant="primary" title="Este reporte contiene datos personales"
          [description]="avisoPersonal()" confirmLabel="Descargar" cancelLabel="Cancelar" (confirm)="descargar()" (cancel)="pendiente.set(null)" />
      }
    </div>
  `,
  styles: `
    .formulario { display: grid; gap: var(--space-m); margin-bottom: var(--space-m); }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(18rem, 100%), 1fr)); gap: var(--space-m); }
    .campo select { width: 100%; min-width: 0; text-overflow: ellipsis; }
    .campo { min-width: 0; display: grid; gap: var(--space-3xs); color: var(--color-ink-muted); font-size: 0.875rem; font-weight: 600; }
    .bloque { display: grid; gap: var(--space-m); }
    .casillas { display: grid; gap: var(--space-xs); margin: 0; padding: 0; border: 0; min-width: 0; }
    .casillas legend { padding: 0; margin-bottom: var(--space-2xs); font-weight: 650; }
    .casilla { display: flex; align-items: flex-start; gap: var(--space-xs); }
    .casilla input { flex: none; width: 1.125rem; height: 1.125rem; margin-top: 0.2rem; accent-color: var(--color-primary); }
    .casilla span { display: grid; gap: var(--space-3xs); }
    .descripcion, .tenue, .meta { color: var(--color-ink-muted); font-size: 0.875rem; font-weight: 400; }
    .error { margin: 0; color: var(--color-danger-ink); font-weight: 500; }
    .estado { margin: 0; color: var(--color-ink-muted); text-align: right; }
    .acciones { display: flex; justify-content: flex-end; }
    .historial { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .historial li { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; align-items: center; gap: var(--space-s); padding: var(--space-2xs) 0; border-bottom: 1px solid var(--color-border); }
    .historial li:last-child { border-bottom: 0; }
    .titulo { display: grid; min-width: 0; }
    .titulo .descripcion { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    @media (max-width: 40rem) { .historial li { grid-template-columns: 1fr; gap: var(--space-3xs); } .historial .btn { justify-self: start; } }
  `,
})
export class DocenteReportesComponent {
  private readonly docente = inject(DocenteService);
  private readonly analitica = inject(AnaliticaService);
  private readonly api = inject(ReportesService);
  private readonly route = inject(ActivatedRoute);

  protected readonly tipos = TIPOS;
  protected readonly formatos = FORMATOS;

  protected readonly cursos = signal<CursoDocente[] | null>(null);
  protected readonly errorCarga = signal(false);
  protected readonly cursoId = signal<number | null>(null);
  protected readonly sesiones = signal<SesionResumenDocente[] | null>(null);
  protected readonly sesionId = signal<number | null>(null);
  protected readonly alumnos = signal<AlumnoSesionItem[] | null>(null);
  protected readonly usuarioId = signal<number | null>(null);

  protected readonly tipo = signal<string | number>('informe_actividad');
  protected readonly formato = signal<string | number>('pdf');
  protected readonly incluirNumero = signal(false);
  protected readonly incluirIa = signal(false);
  protected readonly soloCompleto = signal(false);

  protected readonly generando = signal(false);
  protected readonly error = signal('');
  protected readonly pendiente = signal<SolicitudReporte | null>(null);
  protected readonly historial = signal<HistorialReporte[] | null>(null);

  private sesionesDe: number | null = null;
  private alumnosDe: number | null = null;

  protected readonly valido = computed(() => {
    if (this.cursoId() === null) return false;
    if (this.tipo() === 'planilla_curso') return true;
    if (this.sesionId() === null) return false;
    return this.tipo() !== 'informe_estudiante' || this.usuarioId() !== null;
  });

  protected readonly avisoPersonal = computed(() => {
    const numero = (this.pendiente()?.incluir_numero ?? false) ? ' y el número de estudiante' : '';
    return `El archivo incluye los nombres${numero} de los estudiantes. Guárdalo y compártelo con cuidado, solo con quien corresponda.`;
  });

  constructor() {
    // Los atajos de otras pantallas llegan con lo ya elegido: ?tipo=…&curso=…&sesion=…&usuario=…
    const q = this.route.snapshot.queryParamMap;
    const tipo = q.get('tipo');
    if (tipo && TIPOS.some(t => t.valor === tipo)) this.tipo.set(tipo);
    this.cursoId.set(this.numero(q.get('curso')));
    this.sesionId.set(this.numero(q.get('sesion')));
    this.usuarioId.set(this.numero(q.get('usuario')));

    effect(() => {
      const curso = this.cursoId();
      if (curso !== null && this.tipo() !== 'planilla_curso') untracked(() => this.cargarSesiones(curso));
    });
    effect(() => {
      const sesion = this.sesionId();
      if (sesion !== null && this.tipo() === 'informe_estudiante') untracked(() => this.cargarAlumnos(sesion));
    });
    this.cargarCursos();
    this.cargarHistorial();
  }

  protected etiquetaTipo = (t: TipoReporte) => ETIQUETA_TIPO_REPORTE[t];

  private numero(v: string | null): number | null {
    const n = Number(v);
    return v !== null && Number.isInteger(n) && n > 0 ? n : null;
  }

  protected cargarCursos(): void {
    this.errorCarga.set(false);
    this.docente.getCursos().subscribe({
      next: cursos => {
        this.cursos.set(cursos);
        if (cursos.some(c => c.id_curso_anio === this.cursoId())) return;
        if (this.sesionId() === null || cursos.length === 0) { this.cursoId.set(cursos[0]?.id_curso_anio ?? null); return; }
        // Llegó una actividad sin curso (atajo del informe de un estudiante): se busca a qué curso pertenece.
        forkJoin(cursos.map(c => this.analitica.getSesionesCurso(c.id_curso_anio))).subscribe({
          next: listas => {
            const i = listas.findIndex(l => l.some(s => s.id_sesion === this.sesionId()));
            this.cursoId.set(cursos[Math.max(i, 0)].id_curso_anio);
          },
          error: () => this.cursoId.set(cursos[0].id_curso_anio),
        });
      },
      error: () => this.errorCarga.set(true),
    });
  }

  private cargarSesiones(curso: number): void {
    if (this.sesionesDe === curso) return;
    this.sesionesDe = curso;
    this.sesiones.set(null);
    this.analitica.getSesionesCurso(curso).subscribe({
      next: todas => {
        if (this.cursoId() !== curso) return;
        const cerradas = todas.filter(s => s.estado_sesion === 'Cerrada');
        this.sesiones.set(cerradas);
        if (!cerradas.some(s => s.id_sesion === this.sesionId())) this.sesionId.set(null);
      },
      error: () => { this.sesionesDe = null; this.sesiones.set([]); },
    });
  }

  private cargarAlumnos(sesion: number): void {
    if (this.alumnosDe === sesion) return;
    this.alumnosDe = sesion;
    this.alumnos.set(null);
    this.analitica.getAlumnosSesion(sesion).subscribe({
      next: todos => {
        if (this.sesionId() !== sesion) return;
        const enviaron = todos.filter(a => a.finalizo);
        this.alumnos.set(enviaron);
        if (!enviaron.some(a => a.id_usuario === this.usuarioId())) this.usuarioId.set(null);
      },
      error: () => { this.alumnosDe = null; this.alumnos.set([]); },
    });
  }

  protected elegirCurso(valor: string): void {
    this.sesionesDe = null;
    this.alumnosDe = null;
    this.sesiones.set(null);
    this.alumnos.set(null);
    this.sesionId.set(null);
    this.usuarioId.set(null);
    this.cursoId.set(this.numero(valor));
  }

  protected elegirSesion(valor: string): void {
    this.alumnosDe = null;
    this.alumnos.set(null);
    this.usuarioId.set(null);
    this.sesionId.set(this.numero(valor));
  }

  protected elegirAlumno(valor: string): void {
    this.usuarioId.set(this.numero(valor));
  }

  private solicitud(): SolicitudReporte {
    const tipo = this.tipo() as TipoReporte;
    return {
      tipo, formato: this.formato() as FormatoReporte,
      id_curso_anio: tipo === 'planilla_curso' ? this.cursoId() ?? undefined : undefined,
      id_sesion: tipo !== 'planilla_curso' ? this.sesionId() ?? undefined : undefined,
      id_usuario: tipo === 'informe_estudiante' ? this.usuarioId() ?? undefined : undefined,
      incluir_numero: this.incluirNumero(),
      incluir_recomendaciones_ia: tipo !== 'planilla_curso' && this.incluirIa(),
      solo_recorrido_completo: tipo === 'informe_actividad' && this.soloCompleto(),
    };
  }

  /** Todos los reportes llevan nombres de estudiantes: antes de descargar se avisa. */
  protected pedir(evento: Event): void {
    evento.preventDefault();
    if (this.valido() && !this.generando()) this.pendiente.set(this.solicitud());
  }

  protected volverAGenerar(h: HistorialReporte): void {
    if (this.generando()) return;
    this.pendiente.set({
      tipo: h.tipo, formato: h.formato, id_sesion: h.alcance.id_sesion, id_usuario: h.alcance.id_usuario, id_curso_anio: h.alcance.id_curso_anio,
      incluir_numero: h.incluye_numero, incluir_recomendaciones_ia: h.alcance.incluir_recomendaciones_ia ?? false,
      solo_recorrido_completo: h.alcance.solo_recorrido_completo ?? false,
    });
  }

  protected descargar(): void {
    const solicitud = this.pendiente();
    if (!solicitud) return;
    this.pendiente.set(null);
    this.generando.set(true);
    this.error.set('');
    this.api.generar(solicitud).subscribe({
      next: archivo => {
        this.api.guardar(archivo);
        this.generando.set(false);
        this.cargarHistorial();
      },
      error: async (e: HttpErrorResponse) => {
        this.error.set(await this.api.mensajeDeError(e));
        this.generando.set(false);
      },
    });
  }

  protected cargarHistorial(): void {
    this.api.historial().subscribe({ next: h => this.historial.set(h), error: () => this.historial.set([]) });
  }
}
