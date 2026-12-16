import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { Subscription, catchError, of } from 'rxjs';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { DocenteDashboardResumen } from '../../../core/models/analitica.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { AuthService } from '../../../core/services/auth.service';
import { DistributionBarComponent } from '../../../shared/charts/distribution-bar/distribution-bar';
import { formatearPorcentaje, tonoPorLogro } from '../../../shared/charts/logro';
import { ProgressRingComponent } from '../../../shared/charts/progress-ring/progress-ring';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { CardComponent } from '../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatTileComponent } from '../../../shared/ui/stat-tile/stat-tile';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

@Component({
  selector: 'app-docente-dashboard',
  imports: [RouterLink, DatePipe, PageHeaderComponent, CardComponent, StatTileComponent, ProgressRingComponent, DistributionBarComponent,
    StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent, ConfirmDialogComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="'Hola, ' + (usuario()?.nombre_usuario ?? '')" subtitulo="Este es el resumen de tus cursos y actividades.">
        @if (conSelector(); as r) {
          <label acciones class="selector-curso">Ver el resumen de
            <select class="field" (change)="elegirCurso($any($event.target).value)">
              <option value="" [selected]="cursoElegido() === null">Todos mis cursos ({{ r.cursos_activos.length }})</option>
              @for (c of r.cursos_activos; track c.id_curso_anio) {
                <option [value]="c.id_curso_anio" [selected]="c.id_curso_anio === cursoElegido()">{{ c.nombre_curso }}</option>
              }
              @if (r.curso_seleccionado && !enLista(r, r.curso_seleccionado.id_curso_anio)) {
                <option [value]="r.curso_seleccionado.id_curso_anio" selected>{{ r.curso_seleccionado.nombre_curso }} ({{ r.curso_seleccionado.anio }})</option>
              }
            </select>
          </label>
        }
      </app-page-header>

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar tu resumen." (reintentar)="cargar()" />
      } @else if (!resumen()) {
        <div class="rejilla"><app-skeleton variante="tile" [cantidad]="3" /></div>
      } @else if (resumen(); as r) {
        @if (accionError()) { <p class="aviso-error" role="alert">{{ accionError() }}</p> }

        @if (abiertas().length) {
          <section class="abiertas" aria-label="Actividades abiertas">
            @for (s of abiertas(); track s.id_sesion) {
              <div class="abierta">
                <app-icon name="clock" />
                <div class="datos">
                  <strong>{{ s.nombre_actividad }}</strong>
                  <span>{{ s.nombre_curso }} · Sala {{ s.codigo_sesion }} · desde el {{ s.fecha_inicio | date: 'dd-MM-yyyy' }}</span>
                </div>
                <span class="participan num">{{ s.total_ingresaron }} de {{ s.total_matriculados }} han ingresado</span>
                <button type="button" class="btn btn-secondary btn-sm" [disabled]="cerrando() === s.id_sesion" (click)="pedirCierre(s.id_sesion, s.nombre_actividad)">
                  {{ cerrando() === s.id_sesion ? 'Cerrando…' : 'Cerrar actividad' }}
                </button>
              </div>
            }
          </section>
        }

        <div class="indicadores">
          <app-card titulo="Logro promedio" [explicacion]="explicacionLogro()" [compacta]="true">
            <app-progress-ring [valor]="r.promedio_logro_general" leyenda="de logro" />
            <p class="pie-card">{{ pieLogro() }}</p>
            @if (mezclaCursos()) { <p class="pie-card aviso-cursos">Incluye varios cursos juntos: elige uno arriba para ver su logro por separado.</p> }
          </app-card>
          <app-card titulo="Cómo se distribuyen los resultados" [descripcion]="alcance()"
            explicacion="Cuenta participaciones evaluadas en las actividades cerradas de este alcance: una misma persona puede aparecer en varias actividades.">
            <app-distribution-bar [distribucion]="r.distribucion_logro" />
          </app-card>
          <div class="tiles">
            <app-stat-tile etiqueta="Actividades cerradas" icono="clipboard-list" [valor]="r.total_sesiones_realizadas" [detalle]="detalleActividades()" />
            @if (r.curso_seleccionado; as c) {
              <app-stat-tile etiqueta="Estudiantes" icono="users" [valor]="c.total_alumnos" [detalle]="c.nombre_curso" />
            } @else {
              <app-stat-tile etiqueta="Cursos activos" icono="book-open" [valor]="r.total_cursos_activos" [detalle]="'año ' + (r.cursos_activos[0]?.anio ?? '')" />
            }
          </div>
        </div>

        @if (r.foco_ultima_actividad; as f) {
          <div class="encabezado-foco">
            <h2>Para reforzar</h2>
            <p>De la última actividad cerrada: <strong>{{ f.nombre_actividad }}</strong> · {{ f.nombre_curso }} ({{ f.n_estudiantes }} estudiantes considerados).</p>
          </div>
          <div class="dos">
            <app-card titulo="Objetivos que requieren refuerzo" descripcion="Con logro bajo {{ f.umbral }} %. Revisa cuántas preguntas respaldan cada porcentaje.">
              <ul class="lista">
                @for (o of f.oas_a_reforzar; track o.id_oa) {
                  <li>
                    <a [routerLink]="['/docente/sesiones', f.id_sesion, 'objetivos']" [queryParams]="{ oa: o.id_oa }">
                      <span class="fila"><strong>{{ o.codigo }}</strong><app-status-pill [texto]="fmt(o.logro)" [tono]="tono(o.logro)" /></span>
                      <span class="desc">{{ o.descripcion }}</span>
                      <span class="meta">{{ o.n_preguntas }} {{ o.n_preguntas === 1 ? 'pregunta' : 'preguntas' }} · {{ o.n_estudiantes }} estudiantes</span>
                    </a>
                  </li>
                } @empty { <li class="vacio-lista">Ningún objetivo quedó bajo el umbral en esta actividad.</li> }
              </ul>
            </app-card>
            <app-card titulo="Estudiantes que requieren revisión" descripcion="Ordenados por prioridad. Es una guía, no una calificación.">
              <ul class="lista">
                @for (e of f.estudiantes_a_revisar; track e.id_usuario) {
                  <li>
                    <a [routerLink]="['/docente/sesiones', f.id_sesion, 'alumnos', e.id_usuario]">
                      <span class="fila"><strong>{{ e.nombre }}</strong><app-status-pill [texto]="pill(e.prioridad).texto" [tono]="pill(e.prioridad).tono" /></span>
                      <span class="desc">{{ e.motivo }}</span>
                    </a>
                  </li>
                } @empty { <li class="vacio-lista">Nadie requiere revisión prioritaria en esta actividad.</li> }
              </ul>
              <a class="btn btn-ghost btn-sm ver-todos" [routerLink]="['/docente/sesiones', f.id_sesion, 'estudiantes']">Ver todos los estudiantes</a>
            </app-card>
          </div>
        }

        <div class="dos asimetrico">
          <app-card titulo="Actividades recientes" [descripcion]="alcance()">
            @if (r.ultimas_sesiones.length) {
              <div class="tabla-marco sin-borde">
                <table class="tabla tabla-apilada">
                  <caption class="sr-only">Actividades recientes con su estado y logro</caption>
                  <thead><tr><th scope="col">Actividad</th><th scope="col">Curso</th><th scope="col">Fecha</th><th scope="col">Estado</th><th scope="col" class="num-col">Logro</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
                  <tbody>
                    @for (s of r.ultimas_sesiones; track s.id_sesion) {
                      <tr>
                        <th scope="row" class="nombre" data-etiqueta="Actividad">{{ s.nombre_actividad }}<span class="sala">Sala {{ s.codigo_sesion }}</span></th>
                        <td data-etiqueta="Curso">{{ s.nombre_curso }}</td>
                        <td data-etiqueta="Fecha" class="num">{{ s.fecha_inicio | date: 'dd-MM-yyyy' }}</td>
                        <td data-etiqueta="Estado"><app-status-pill [texto]="estado(s.estado_sesion).texto" [tono]="estado(s.estado_sesion).tono" /></td>
                        <td data-etiqueta="Logro" class="num-col num">{{ s.promedio_logro_si === null ? '—' : fmt(s.promedio_logro_si) }}</td>
                        <td data-etiqueta=""><a class="btn btn-ghost btn-sm" [routerLink]="['/docente/sesiones', s.id_sesion]">{{ s.estado_sesion === 'Cerrada' ? 'Ver resultados' : 'Abrir' }}</a></td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            } @else {
              <app-empty-state titulo="Aún no hay actividades" descripcion="Cuando tus estudiantes jueguen una actividad, sus resultados aparecerán aquí." icono="clipboard-list" />
            }
          </app-card>
          <app-card titulo="Mis cursos">
            <ul class="lista cursos">
              @for (c of r.cursos_activos; track c.id_curso_anio) {
                <li><a [routerLink]="['/docente/cursos', c.id_curso_anio]">
                  <span class="fila"><strong>{{ c.nombre_curso }}</strong><span class="chip num">{{ c.total_alumnos }} estudiantes</span></span>
                  @if (c.asignatura) { <span class="meta">{{ c.asignatura }}</span> }
                </a></li>
              } @empty { <li class="vacio-lista">Aún no tienes cursos asignados.</li> }
            </ul>
          </app-card>
        </div>
      }
    </div>

    <app-confirm-dialog [open]="!!pendiente()" title="¿Cerrar esta actividad?"
      [description]="'«' + (pendiente()?.nombre ?? '') + '» dejará de recibir respuestas y se calculará el análisis final. Esta acción no se puede deshacer.'"
      confirmLabel="Cerrar actividad" cancelLabel="Mantener abierta" (confirm)="confirmarCierre()" (cancel)="pendiente.set(null)" />
  `,
  styles: `
    .rejilla { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(14rem, 100%), 1fr)); gap: var(--space-m); }
    .aviso-error { margin: 0 0 var(--space-s); color: var(--color-danger-ink); }
    .abiertas { display: grid; gap: var(--space-xs); margin-bottom: var(--space-m); }
    .abierta { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-s); padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-primary); border-radius: var(--radius-card); background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .abierta .datos { display: grid; flex: 1 1 14rem; min-width: 0; }
    .abierta .datos span, .participan { color: var(--color-ink-muted); font-size: 0.875rem; }
    .indicadores { display: grid; grid-template-columns: minmax(12rem, 14rem) minmax(0, 1.4fr) minmax(min(12rem, 100%), 1fr); gap: var(--space-m); align-items: stretch; }
    .tiles { display: grid; gap: var(--space-m); }
    .pie-card { margin: var(--space-xs) 0 0; color: var(--color-ink-muted); font-size: 0.875rem; text-align: center; }
    .aviso-cursos { color: var(--color-primary-ink); }
    .selector-curso { display: grid; gap: var(--space-3xs); min-width: min(16rem, 100%); color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 600; }
    .encabezado-foco { margin: var(--space-l) 0 var(--space-s); }
    .encabezado-foco h2 { font-size: var(--step-2); }
    .encabezado-foco p { margin: var(--space-3xs) 0 0; color: var(--color-ink-muted); }
    .dos { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(22rem, 100%), 1fr)); gap: var(--space-m); }
    .dos.asimetrico { grid-template-columns: minmax(0, 2fr) minmax(min(16rem, 100%), 1fr); margin-top: var(--space-l); }
    .lista { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .lista a { display: grid; gap: var(--space-3xs); padding: var(--space-xs); border-radius: var(--radius-control); color: inherit; text-decoration: none; transition: background var(--dur-fast) var(--ease); }
    .lista a:hover { background: var(--color-surface-muted); }
    .fila { display: flex; align-items: center; justify-content: space-between; gap: var(--space-xs); }
    .desc { color: var(--color-ink-muted); font-size: 0.9375rem; }
    .meta { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .vacio-lista { padding: var(--space-xs); color: var(--color-ink-muted); }
    .ver-todos { margin-top: var(--space-xs); }
    .sin-borde { border: 0; border-radius: 0; background: transparent; }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .sala { display: block; color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 400; }
    @media (max-width: 80rem) { .dos.asimetrico { grid-template-columns: 1fr; } }
    @media (max-width: 64rem) { .indicadores { grid-template-columns: 1fr 1fr; } .tiles { grid-column: 1 / -1; grid-template-columns: 1fr 1fr; } .dos.asimetrico { grid-template-columns: 1fr; } }
    @media (max-width: 40rem) { .indicadores, .tiles { grid-template-columns: 1fr; } .dos { grid-template-columns: 1fr; } }
  `,
})
export class DocenteDashboardComponent {
  private readonly api = inject(AnaliticaService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private peticion?: Subscription;

  /** Curso al que se limita el resumen (viaja en la dirección: `?curso=`); null = todos los cursos del año. */
  protected readonly cursoElegido = signal<number | null>(this.leerCursoDeLaDireccion());

  protected readonly usuario = toSignal(this.auth.me().pipe(catchError(() => of(null))), { initialValue: null });
  protected readonly resumen = signal<DocenteDashboardResumen | null>(null);
  protected readonly error = signal(false);
  protected readonly accionError = signal('');
  protected readonly cerrando = signal<number | null>(null);
  protected readonly pendiente = signal<{ id: number; nombre: string } | null>(null);

  protected readonly abiertas = computed(() => (this.resumen()?.ultimas_sesiones ?? []).filter(s => s.estado_sesion === 'En_Curso'));

  protected readonly fmt = formatearPorcentaje;
  protected readonly tono = tonoPorLogro;
  /** El selector solo aparece si hay algo que elegir. (Un único @if: así Angular lo proyecta en las acciones del encabezado.) */
  protected readonly conSelector = computed(() => {
    const r = this.resumen();
    return r && (r.cursos_activos.length > 1 || r.curso_seleccionado) ? r : null;
  });

  /** A qué se refiere lo que se ve: un curso o todos. Se repite junto a las cifras para que nunca haya dudas. */
  protected readonly alcance = computed(() => {
    const r = this.resumen();
    if (!r) return '';
    if (r.curso_seleccionado) return r.curso_seleccionado.nombre_curso;
    return r.cursos_activos.length > 1 ? `Todos tus cursos (${r.cursos_activos.length})` : (r.cursos_activos[0]?.nombre_curso ?? 'Tus cursos');
  });

  protected readonly pieLogro = computed(() => {
    const r = this.resumen();
    if (!r) return '';
    if (r.promedio_logro_general === null) {
      return r.curso_seleccionado ? 'Aún no hay actividades cerradas en este curso.' : 'Aún no hay actividades cerradas.';
    }
    const n = r.n_actividades_en_promedio ?? r.total_sesiones_realizadas;
    return `${this.alcance()} · ${n} ${n === 1 ? 'actividad cerrada' : 'actividades cerradas'} · ${r.n_evaluaciones ?? 0} participaciones evaluadas.`;
  });

  protected readonly explicacionLogro = computed(() =>
    `Promedio del logro de los estudiantes evaluados en las actividades cerradas de: ${this.alcance() || 'tus cursos'}. `
    + 'Cada estudiante cuenta una vez por actividad, así que una actividad con más estudiantes pesa más. Las actividades abiertas no se incluyen.');

  /** Varios cursos (que pueden ser de niveles distintos) promediados juntos: se avisa para que se lea con cuidado. */
  protected readonly mezclaCursos = computed(() => {
    const r = this.resumen();
    return !!r && (r.cursos_en_alcance ?? 1) > 1 && r.promedio_logro_general !== null;
  });

  protected readonly detalleActividades = computed(() => {
    const r = this.resumen();
    const abiertas = r?.total_sesiones_abiertas ?? 0;
    return abiertas > 0 ? `${abiertas} ${abiertas === 1 ? 'abierta, aparte' : 'abiertas, aparte'}` : this.alcance();
  });

  protected estado = (valor: string) => etiquetar('sesion', valor);
  protected pill = (valor: string) => etiquetar('prioridad', valor);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.peticion?.unsubscribe();   // si se cambia de curso rápido, solo vale la última respuesta
    this.peticion = this.api.getResumenDocente(this.cursoElegido()).subscribe({
      next: r => this.resumen.set(r),
      error: (e: HttpErrorResponse) => {
        // Un curso de la dirección que no es del docente: se vuelve a «todos» en vez de mostrar un error.
        if (e.status === 403 && this.cursoElegido() !== null) {
          this.cursoElegido.set(null);
          this.actualizarDireccion();
          this.cargar();
        } else {
          this.error.set(true);
        }
      },
    });
  }

  protected elegirCurso(valor: string): void {
    this.cursoElegido.set(valor ? Number(valor) : null);
    this.actualizarDireccion();
    this.cargar();
  }

  protected enLista(r: DocenteDashboardResumen, id: number): boolean {
    return r.cursos_activos.some(c => c.id_curso_anio === id);
  }

  private actualizarDireccion(): void {
    void this.router.navigate([], { relativeTo: this.route, queryParams: { curso: this.cursoElegido() }, queryParamsHandling: 'merge', replaceUrl: true });
  }

  private leerCursoDeLaDireccion(): number | null {
    const id = Number(this.route.snapshot.queryParamMap.get('curso'));
    return Number.isInteger(id) && id > 0 ? id : null;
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
      next: () => { this.cerrando.set(null); this.cargar(); },
      error: () => {
        this.accionError.set('No pudimos cerrar la actividad. Revisa tu conexión e inténtalo de nuevo.');
        this.cerrando.set(null);
      },
    });
  }
}
