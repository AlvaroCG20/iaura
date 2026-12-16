import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { catchError, of } from 'rxjs';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { AlumnoDashboardResumen, ObjetivoFoco } from '../../../core/models/analitica.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { AuthService } from '../../../core/services/auth.service';
import { formatearDuracion, formatearMinutos } from '../../../core/utils/duracion';
import { ProgressRingComponent } from '../../../shared/charts/progress-ring/progress-ring';
import { formatearPorcentaje } from '../../../shared/charts/logro';
import { CardComponent } from '../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatTileComponent } from '../../../shared/ui/stat-tile/stat-tile';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

@Component({
  selector: 'app-alumno-dashboard',
  imports: [RouterLink, DatePipe, PageHeaderComponent, CardComponent, StatTileComponent, ProgressRingComponent, StatusPillComponent,
    SkeletonComponent, ErrorStateComponent, EmptyStateComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="'Hola, ' + (usuario()?.nombre_usuario ?? '')" subtitulo="Aquí ves cómo te ha ido y qué contenidos conviene repasar." />

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar tu resumen." (reintentar)="cargar()" />
      } @else if (resumen(); as r) {
        <div class="indicadores">
          <app-card titulo="Tu logro promedio" explicacion="Porcentaje de preguntas que respondiste bien, promediado entre las actividades que ya tienen resultados." [compacta]="true">
            <app-progress-ring [valor]="r.promedio_logro" leyenda="de logro" />
            <p class="pie">{{ r.promedio_logro === null ? 'Tus resultados aparecerán cuando tu docente cierre una actividad.' : 'Promedio de ' + r.total_resultados_disponibles + ' ' + (r.total_resultados_disponibles === 1 ? 'actividad' : 'actividades') + '.' }}</p>
          </app-card>

          <div class="tiles">
            <app-stat-tile etiqueta="Actividades realizadas" icono="clipboard-list" [valor]="r.total_actividades_realizadas"
              [detalle]="r.total_resultados_disponibles + ' con resultados disponibles'" />
            <app-stat-tile etiqueta="Tiempo promedio por actividad" icono="clock" [valor]="r.tiempo_promedio_minutos ? duracionMin(r.tiempo_promedio_minutos) : null"
              detalle="Lo que te demoraste en enviar cada actividad"
              explicacion="Es el tiempo que registró el juego entre que entraste y enviaste. En el juego puedes explorar libremente, así que no mide cuánto te costó cada pregunta ni tu esfuerzo, y no cambia tu resultado." />
          </div>

          <app-card titulo="Tu foco" descripcion="Según tus resultados en las actividades con resultados disponibles.">
            @if (r.fortalezas?.length || r.por_repasar?.length) {
              <div class="foco">
                <section aria-labelledby="foco-fuertes">
                  <h3 id="foco-fuertes" class="foco-titulo ok"><app-icon name="circle-check" [size]="18" /> Tus fortalezas</h3>
                  @if (r.fortalezas?.length) {
                    <ul>
                      @for (o of r.fortalezas; track o.id_oa) {
                        <li><strong>{{ o.nombre }}</strong><small>{{ detalle(o) }}</small></li>
                      }
                    </ul>
                  } @else { <p class="vacio">Aún no logras un objetivo completo (75 % o más). ¡Sigue practicando!</p> }
                </section>
                <section aria-labelledby="foco-repasar">
                  <h3 id="foco-repasar" class="foco-titulo rep"><app-icon name="target" [size]="18" /> Para repasar</h3>
                  @if (r.por_repasar?.length) {
                    <ul>
                      @for (o of r.por_repasar; track o.id_oa) {
                        <li><strong>{{ o.nombre }}</strong><small>{{ detalle(o) }}</small></li>
                      }
                    </ul>
                  } @else { <p class="vacio">¡Lograste todos los objetivos de tus actividades!</p> }
                </section>
              </div>
            } @else {
              <p class="vacio">Cuando tengas resultados, aquí verás en qué te fue mejor y qué conviene repasar.</p>
            }
          </app-card>
        </div>

        <app-card titulo="Tus actividades recientes">
          @if (r.ultimas_actividades.length) {
            <div class="tabla-marco sin-borde">
              <table class="tabla tabla-apilada">
                <caption class="sr-only">Tus actividades recientes</caption>
                <thead><tr><th scope="col">Actividad</th><th scope="col">Fecha</th><th scope="col">Tiempo</th><th scope="col">Resultado</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
                <tbody>
                  @for (a of r.ultimas_actividades; track a.id_participacion) {
                    <tr>
                      <th scope="row" class="nombre" data-etiqueta="Actividad">{{ a.nombre_actividad }}</th>
                      <td data-etiqueta="Fecha" class="num">{{ a.fecha_inicio | date: 'dd-MM-yyyy' }}</td>
                      <td data-etiqueta="Tiempo" class="num">{{ duracion(a.tiempo_demorado_total_segundos) }}</td>
                      <td data-etiqueta="Resultado">
                        @if (a.resultados_disponibles && a.porcentaje_logro !== null) {
                          <app-status-pill [texto]="fmt(a.porcentaje_logro) + ' · ' + nivel(a.nivel_logro).texto" [tono]="nivel(a.nivel_logro).tono" />
                        } @else { <span class="tenue">Disponible cuando tu docente cierre la actividad</span> }
                      </td>
                      <td data-etiqueta="">@if (a.resultados_disponibles) { <a class="btn btn-ghost btn-sm" [routerLink]="['/alumno/actividades', a.id_participacion]">Ver resultados</a> }</td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
            <a class="btn btn-secondary ver-todas" routerLink="/alumno/actividades">Ver todas mis actividades <app-icon name="arrow-right" [size]="16" /></a>
          } @else {
            <app-empty-state titulo="Aún no has hecho actividades" descripcion="Cuando juegues una actividad, tus resultados aparecerán aquí." icono="clipboard-list" />
          }
        </app-card>
      } @else {
        <app-skeleton variante="tile" [cantidad]="3" />
      }
    </div>
  `,
  styles: `
    .indicadores { display: grid; grid-template-columns: minmax(12rem, 15rem) minmax(0, 1fr) minmax(0, 1.2fr); gap: var(--space-m); margin-bottom: var(--space-m); }
    .tiles { display: grid; gap: var(--space-m); align-content: start; }
    .pie { margin: var(--space-xs) 0 0; color: var(--color-ink-muted); font-size: 0.875rem; text-align: center; }
    .foco { display: grid; gap: var(--space-m); }
    .foco ul { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    .foco li { display: grid; gap: var(--space-3xs); padding-left: var(--space-s); border-left: 3px solid var(--color-border); }
    .foco section:first-child li { border-left-color: var(--color-success-ink); }
    .foco section:last-child li { border-left-color: var(--color-warning-ink); }
    .foco small { color: var(--color-ink-muted); }
    .foco-titulo { display: flex; align-items: center; gap: var(--space-2xs); margin: 0 0 var(--space-xs); font-size: 0.9375rem; }
    .foco-titulo.ok { color: var(--color-success-ink); }
    .foco-titulo.rep { color: var(--color-warning-ink); }
    .vacio, .tenue { margin: 0; color: var(--color-ink-muted); }
    .sin-borde { border: 0; border-radius: 0; background: transparent; }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .ver-todas { margin-top: var(--space-s); }
    @media (max-width: 64rem) { .indicadores { grid-template-columns: 1fr 1fr; } .indicadores > :last-child { grid-column: 1 / -1; } }
    @media (max-width: 40rem) { .indicadores { grid-template-columns: 1fr; } }
  `,
})
export class AlumnoDashboardComponent {
  private readonly api = inject(AnaliticaService);
  private readonly auth = inject(AuthService);

  protected readonly usuario = toSignal(this.auth.me().pipe(catchError(() => of(null))), { initialValue: null });
  protected readonly resumen = signal<AlumnoDashboardResumen | null>(null);
  protected readonly error = signal(false);

  protected readonly fmt = formatearPorcentaje;
  protected readonly duracion = formatearDuracion;
  protected readonly duracionMin = formatearMinutos;

  /** «3 de 4 preguntas correctas · 75 %», con el código del OA para ubicarlo en el currículo. */
  protected detalle(o: ObjetivoFoco): string {
    const codigo = o.codigo ? `${o.codigo} · ` : '';
    return `${codigo}${o.n_correctas} de ${o.n_preguntas} ${o.n_preguntas === 1 ? 'pregunta correcta' : 'preguntas correctas'} · ${this.fmt(o.porcentaje_logro)}`;
  }
  protected nivel = (valor: string | null) => etiquetar('nivel', valor);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.api.getResumenAlumno().subscribe({
      next: r => this.resumen.set(r),
      error: () => this.error.set(true),
    });
  }
}
