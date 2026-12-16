import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { catchError, forkJoin, map, of, switchMap } from 'rxjs';
import { SesionResumenDocente } from '../../../core/models/analitica.model';
import { CursoDocente } from '../../../core/models/usuario.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { DocenteService } from '../../../core/services/docente.service';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

/** Selector de sesión para el espacio de contextualización (acceso restringido por guard y por el backend). */
@Component({
  selector: 'app-contextualizacion',
  imports: [FormsModule, RouterLink, DatePipe, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Contextualización IA" subtitulo="Elige una sesión para preparar, revisar o consultar sus preguntas contextualizadas." />

      @if (error()) {
        <app-error-state titulo="No pudimos abrir el espacio de contextualización" [mensaje]="error()" (reintentar)="cargar()" />
      } @else if (!cargado()) {
        <app-skeleton variante="row" [cantidad]="4" />
      } @else {
        @if (advertencia()) {
          <p class="parcial" role="status"><strong>Carga parcial.</strong> {{ advertencia() }} <button type="button" class="btn btn-ghost btn-sm" (click)="cargar()">Reintentar</button></p>
        }

        @if (sesiones().length === 0) {
          <app-empty-state titulo="Aún no hay sesiones disponibles" descripcion="Cuando exista una sesión en tus cursos, aparecerá aquí para iniciar su contextualización." icono="sparkles">
            <a class="btn btn-secondary" routerLink="/docente/cursos">Revisar mis cursos</a>
          </app-empty-state>
        } @else {
          <div class="barra">
            <p class="resumen" aria-live="polite"><strong class="num">{{ activas().length }}</strong> {{ activas().length === 1 ? 'activa' : 'activas' }} · <strong class="num">{{ historicas().length }}</strong> en historial</p>
            <label class="filtro">Curso
              <select class="field" [ngModel]="curso()" (ngModelChange)="curso.set($event)">
                <option value="todos">Todos los cursos</option>
                @for (c of cursos(); track c.id_curso_anio) { <option [value]="c.id_curso_anio">{{ c.nombre_curso }} · {{ c.anio }}</option> }
              </select>
            </label>
          </div>

          @if (filtradas().length === 0) {
            <app-empty-state titulo="Este curso no tiene sesiones" descripcion="Prueba mostrando todos los cursos." icono="search">
              <button type="button" class="btn btn-secondary" (click)="curso.set('todos')">Mostrar todos los cursos</button>
            </app-empty-state>
          } @else {
            <section aria-labelledby="t-activas" class="grupo">
              <h2 id="t-activas">Sesiones activas</h2>
              <p class="sub">Puedes generar, revisar y aprobar plantillas, y seguir el avance de la generación.</p>
              @for (s of activas(); track s.id_sesion) {
                <article class="sesion">
                  <app-status-pill [texto]="s.estado_sesion === 'Programada' ? 'Programada' : 'En curso'" [tono]="s.estado_sesion === 'Programada' ? 'neutral' : 'primary'" />
                  <div class="datos"><h3>{{ s.nombre_actividad }}</h3><p>{{ s.nombre_curso }} · Sala {{ s.codigo_sesion }}</p></div>
                  <dl><div><dt>Inicio</dt><dd class="num">{{ s.fecha_inicio | date: 'dd-MM-yyyy' }}</dd></div><div><dt>Participación</dt><dd class="num">{{ s.total_ingresaron }} de {{ s.total_matriculados }}</dd></div></dl>
                  <a class="btn btn-primary" [routerLink]="['/docente/contextualizacion', s.id_sesion]">Gestionar contextualización <app-icon name="arrow-right" [size]="16" /></a>
                </article>
              } @empty { <p class="quieto">No hay sesiones activas en esta selección. Puedes consultar las anteriores en el historial.</p> }
            </section>

            <section aria-labelledby="t-historial" class="grupo">
              <h2 id="t-historial">Historial cerrado</h2>
              <p class="sub">Estas contextualizaciones se conservan para consulta; ya no se pueden modificar.</p>
              @for (s of historicas(); track s.id_sesion) {
                <article class="sesion">
                  <app-status-pill [texto]="s.estado_sesion === 'Calculando' ? 'Procesando resultados' : 'Cerrada'" [tono]="s.estado_sesion === 'Calculando' ? 'warning' : 'neutral'" />
                  <div class="datos"><h3>{{ s.nombre_actividad }}</h3><p>{{ s.nombre_curso }} · Sala {{ s.codigo_sesion }}</p></div>
                  <dl><div><dt>Inicio</dt><dd class="num">{{ s.fecha_inicio | date: 'dd-MM-yyyy' }}</dd></div><div><dt>Finalizaron</dt><dd class="num">{{ s.total_finalizaron }} de {{ s.total_matriculados }}</dd></div></dl>
                  <a class="btn btn-secondary" [routerLink]="['/docente/contextualizacion', s.id_sesion]">Revisar contextualización <app-icon name="arrow-right" [size]="16" /></a>
                </article>
              } @empty { <p class="quieto">Aún no hay sesiones en el historial. Cuando una sesión termine, quedará disponible aquí.</p> }
            </section>
          }
        }
      }
    </div>
  `,
  styles: `
    .parcial { margin: 0 0 var(--space-s); padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-warning); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .barra { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: var(--space-s); margin-bottom: var(--space-m); }
    .resumen { margin: 0; color: var(--color-ink-muted); }
    .filtro { display: grid; gap: var(--space-3xs); color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 600; }
    .grupo { display: grid; gap: var(--space-xs); margin-bottom: var(--space-l); }
    .grupo h2 { font-size: var(--step-2); }
    .sub, .quieto { margin: 0; color: var(--color-ink-muted); }
    .sesion { display: grid; grid-template-columns: auto minmax(min(12rem, 100%), 1fr) auto auto; align-items: center; gap: var(--space-s); padding: var(--space-s) var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); box-shadow: var(--shadow-sm); }
    .datos h3 { font-size: var(--step-0); }
    .datos p { margin: var(--space-3xs) 0 0; color: var(--color-ink-muted); font-size: 0.875rem; }
    dl { display: flex; gap: var(--space-m); margin: 0; }
    dt { color: var(--color-ink-muted); font-size: 0.75rem; }
    dd { margin: 0; font-weight: 600; }
    @media (max-width: 64rem) { .sesion { grid-template-columns: 1fr; justify-items: start; } }
  `,
})
export class ContextualizacionComponent {
  private readonly docente = inject(DocenteService);
  private readonly api = inject(AnaliticaService);

  protected readonly cursos = signal<CursoDocente[]>([]);
  protected readonly sesiones = signal<SesionResumenDocente[]>([]);
  protected readonly curso = signal('todos');
  protected readonly cargado = signal(false);
  protected readonly error = signal('');
  protected readonly advertencia = signal('');

  protected readonly filtradas = computed(() => this.curso() === 'todos'
    ? this.sesiones() : this.sesiones().filter(s => String(s.id_curso_anio) === this.curso()));
  protected readonly activas = computed(() => this.filtradas().filter(s => s.estado_sesion === 'En_Curso' || s.estado_sesion === 'Programada'));
  protected readonly historicas = computed(() => this.filtradas().filter(s => s.estado_sesion !== 'En_Curso' && s.estado_sesion !== 'Programada'));

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.cargado.set(false);
    this.error.set('');
    this.advertencia.set('');
    let cursosConError = 0;

    this.docente.getCursos().pipe(
      switchMap(cursos => {
        this.cursos.set(cursos);
        if (cursos.length === 0) return of([] as SesionResumenDocente[]);
        return forkJoin(cursos.map(c => this.api.getSesionesCurso(c.id_curso_anio).pipe(
          catchError(() => {
            cursosConError += 1;
            return of([] as SesionResumenDocente[]);
          }),
        ))).pipe(map(resultados => resultados.flat()));
      }),
    ).subscribe({
      next: sesiones => {
        this.sesiones.set([...sesiones].sort((a, b) =>
          (b.fecha_inicio ? new Date(b.fecha_inicio).getTime() : 0) - (a.fecha_inicio ? new Date(a.fecha_inicio).getTime() : 0)));
        if (cursosConError > 0) {
          this.advertencia.set(`No pudimos consultar ${cursosConError === 1 ? 'un curso' : cursosConError + ' cursos'}. Las sesiones disponibles sí se muestran.`);
        }
        this.cargado.set(true);
      },
      error: () => this.error.set('No pudimos consultar tus cursos y sesiones. Revisa tu conexión e inténtalo nuevamente.'),
    });
  }
}
