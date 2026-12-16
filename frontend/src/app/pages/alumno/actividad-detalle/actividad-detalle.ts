import { NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AnaliticaEstudiante } from '../../../core/models/analitica.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { AlumnoService } from '../../../core/services/alumno.service';
import { formatearDuracion } from '../../../core/utils/duracion';
import { RefuerzoService } from '../../../core/services/refuerzo.service';
import { BarItem, BarListComponent } from '../../../shared/charts/bar-list/bar-list';
import { formatearPorcentaje, textoAciertos } from '../../../shared/charts/logro';
import { ProgressRingComponent } from '../../../shared/charts/progress-ring/progress-ring';
import { FiltroRevision, RevisionListaComponent } from '../../../shared/components/revision-lista/revision-lista';
import { CardComponent } from '../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatTileComponent } from '../../../shared/ui/stat-tile/stat-tile';
import { BuenasPracticasComponent } from '../../../shared/recomendaciones/buenas-practicas';
import { RecomendacionesIaComponent } from '../../../shared/recomendaciones/recomendaciones-ia';

const FILTROS: FiltroRevision[] = ['todas', 'correctas', 'incorrectas', 'sin_responder'];

/** Resultados de una actividad, pensados para leerse de arriba hacia abajo: resultado, fortalezas, revisión y recomendaciones. */
@Component({
  selector: 'app-actividad-detalle',
  imports: [PageHeaderComponent, CardComponent, StatTileComponent, ProgressRingComponent, BarListComponent, RevisionListaComponent,
    SkeletonComponent, ErrorStateComponent, EmptyStateComponent, IconComponent, NgTemplateOutlet,
    BuenasPracticasComponent, RecomendacionesIaComponent, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="datos()?.nombre_actividad ?? 'Resultados de la actividad'" subtitulo="Revisa cómo te fue y qué conviene repasar."
        [migajas]="[{ label: 'Mis actividades', link: '/alumno/actividades' }, { label: datos()?.nombre_actividad ?? 'Resultados' }]" />

      @if (enCurso()) {
        <app-empty-state titulo="Tu docente aún no cierra esta actividad" descripcion="Cuando la cierre podrás ver aquí tus resultados y recomendaciones." icono="hourglass" />
      } @else if (error()) {
        <app-error-state mensaje="No pudimos cargar tus resultados." (reintentar)="cargar()" />
      } @else if (datos(); as d) {
        <nav class="indice" aria-label="En esta página">
          <button type="button" (click)="ir('resultado')">Tu resultado</button>
          <button type="button" (click)="ir('fortalezas')">Fortalezas y por reforzar</button>
          <button type="button" (click)="ir('revision')">Revisión de respuestas</button>
          <button type="button" (click)="ir('recomendaciones')">Recomendaciones</button>
          <button type="button" (click)="ir('practicas')">Buenas prácticas</button>
          <button type="button" (click)="ir('refuerzo')">Practicar más</button>
        </nav>

        @if (!d.finalizo) {
          <p class="aviso" role="status"><strong>No terminaste esta actividad.</strong> Lo que ves es lo registrado hasta ese momento y no refleja todo lo que sabes.</p>
        }

        <section id="resultado" class="seccion" aria-labelledby="t-resultado">
          <h2 id="t-resultado">Tu resultado</h2>
          <div class="resultado">
            <app-card [compacta]="true"><app-progress-ring [valor]="d.porcentaje_logro" leyenda="de logro" />
              <p class="pie">Respondiste bien {{ d.total_correctas }} de {{ d.total_preguntas }} preguntas.</p></app-card>
            <div class="tiles">
              <app-stat-tile etiqueta="Respuestas correctas" icono="circle-check" tono="success" [valor]="d.total_correctas" [detalle]="'de ' + d.total_preguntas + ' preguntas'" />
              <app-stat-tile etiqueta="Para repasar" icono="target" tono="warning" [valor]="d.total_incorrectas" [detalle]="'respondidas con otra alternativa'" />
              <app-stat-tile etiqueta="Sin responder" icono="clock" tono="neutral" [valor]="d.total_descubiertas_sin_responder + d.total_no_encontradas"
                [detalle]="d.es_papel ? d.total_descubiertas_sin_responder + ' en blanco' : d.total_descubiertas_sin_responder + ' vistas sin responder · ' + d.total_no_encontradas + ' no encontradas'" />
              @if (d.finalizo && d.tiempo_total_segundos) {
                <app-stat-tile etiqueta="Tu tiempo" icono="clock" tono="neutral" [valor]="duracion(d.tiempo_total_segundos)"
                  detalle="Entre que entraste y enviaste la actividad"
                  explicacion="Es el tiempo que registró el juego. En el juego puedes explorar libremente, así que no mide cuánto te costó cada pregunta ni tu esfuerzo, y no cambia tu resultado." />
              }
            </div>
          </div>
        </section>

        <section id="fortalezas" class="seccion" aria-labelledby="t-fortalezas">
          <h2 id="t-fortalezas">Fortalezas y por reforzar</h2>
          <div class="dos">
            <app-card titulo="Por eje de contenido" descripcion="De menor a mayor logro: arriba están los que más conviene repasar.">
              <app-bar-list [items]="ejes()" etiqueta="Tu logro por eje de contenido" />
            </app-card>
            <app-card titulo="Por contenido específico" descripcion="Cada barra indica cuántas preguntas de ese contenido respondiste bien.">
              <app-bar-list [items]="objetivos()" etiqueta="Tu logro por contenido" />
              @if (d.desempeno_por_oa.length) {
                <details class="base">
                  <summary>Qué significa cada tema</summary>
                  <dl class="glosario">
                    @for (o of d.desempeno_por_oa; track o.id_oa) {
                      <dt>{{ o.nombre_sencillo || o.descripcion_oa }}</dt>
                      <dd>{{ o.explicacion_sencilla || o.descripcion_oa }}@if (o.nombre_sencillo) { <span class="oficial">Así lo dice el currículo: «{{ o.descripcion_oa }}»</span> }</dd>
                    }
                  </dl>
                </details>
              }
            </app-card>
          </div>
        </section>

        <section id="revision" class="seccion" aria-labelledby="t-revision">
          <h2 id="t-revision">Revisión de respuestas</h2>
          <app-revision-lista [preguntas]="d.revision_preguntas" perspectiva="alumno" [papel]="!!d.es_papel" [filtro]="filtro()" (filtroChange)="cambiarFiltro($event)" />
        </section>

        <section id="recomendaciones" class="seccion" aria-labelledby="t-recomendaciones">
          <h2 id="t-recomendaciones">Recomendaciones para ti</h2>
          <ng-template #reglas>
            <ul class="recomendaciones">
              @for (r of d.recomendaciones; track $index) {
                <li><span class="icono"><app-icon name="lightbulb" /></span><div><strong>{{ r.titulo }}</strong>@if (r.tema) { <span class="chip">{{ r.tema }}</span> }<p>{{ r.mensaje }}</p></div></li>
              }
            </ul>
          </ng-template>
          @if (d.recomendaciones_ia; as ia) {
            <app-recomendaciones-ia [datos]="ia" audiencia="estudiante" origen="tus resultados" [revision]="d.revision_preguntas" [idParticipacion]="d.finalizo ? idParticipacion : null" [valorable]="true" (valoracion)="valorar($event)" />
          } @else if (d.recomendaciones.length) {
            <ng-container [ngTemplateOutlet]="reglas" />
          } @else {
            <app-empty-state titulo="Aún no hay recomendaciones" descripcion="Se generan cuando terminas una actividad con resultados disponibles." icono="lightbulb" />
          }
        </section>

        @if (d.finalizo) {
          <section id="refuerzo" class="seccion" aria-labelledby="t-refuerzo">
            <h2 id="t-refuerzo">¿Quieres practicar más?</h2>
            <app-card>
              <div class="refuerzo">
                <p>Puedes crear una <strong>actividad de refuerzo</strong>: ejercicios nuevos, con otros números y situaciones, sobre lo que más necesitas, y su resolución paso a paso para comparar. Es opcional y la IA la crea solo cuando tú lo pides.</p>
                @if (cupoRefuerzo() === 0) {
                  <p class="tenue" role="status">Ya usaste tus actividades de refuerzo. Puedes volver a resolver las que tienes.</p>
                  <a class="btn btn-secondary" routerLink="/alumno/refuerzo">Ver mi refuerzo</a>
                } @else {
                  @if (cupoRefuerzo() !== null) { <p class="tenue">Te {{ cupoRefuerzo() === 1 ? 'queda' : 'quedan' }} {{ cupoRefuerzo() }} {{ cupoRefuerzo() === 1 ? 'actividad' : 'actividades' }} de refuerzo.</p> }
                  <a class="btn btn-primary" routerLink="/alumno/refuerzo/nuevo" [queryParams]="{ participacion: idParticipacion }"><app-icon name="sparkles" [size]="18" /> Crear actividad de refuerzo</a>
                }
              </div>
            </app-card>
          </section>
        }

        @if (d.finalizo) {
          <section id="practicas" class="seccion" aria-labelledby="t-practicas">
            <h2 id="t-practicas">Buenas prácticas para tu próxima evaluación</h2>
            <app-buenas-practicas [items]="d.buenas_practicas" vacio="No encontramos nada especial que señalar sobre cómo respondiste. ¡Buen trabajo!" />
          </section>
        }
      } @else {
        <app-skeleton variante="tile" [cantidad]="4" />
      }
    </div>
  `,
  styles: `
    .indice { display: flex; flex-wrap: wrap; gap: var(--space-2xs); margin-bottom: var(--space-m); }
    .indice button { min-height: 2.25rem; padding: var(--space-3xs) var(--space-s); border: 1px solid var(--color-border-strong); border-radius: var(--radius-pill); background: var(--color-surface); color: var(--color-ink); font-size: 0.875rem; font-weight: 600; }
    .indice button:hover { border-color: var(--color-primary); color: var(--color-primary); }
    .aviso { margin: 0 0 var(--space-m); padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-warning); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .seccion { display: grid; gap: var(--space-s); margin-bottom: var(--space-l); scroll-margin-top: var(--space-m); }
    .seccion > h2 { font-size: var(--step-2); }
    .resultado { display: grid; grid-template-columns: minmax(12rem, 16rem) minmax(0, 1fr); gap: var(--space-m); }
    .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(13rem, 100%), 1fr)); gap: var(--space-m); }
    .pie { margin: var(--space-xs) 0 0; color: var(--color-ink-muted); text-align: center; font-size: 0.875rem; }
    .dos { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(22rem, 100%), 1fr)); gap: var(--space-m); }
    .recomendaciones { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    .recomendaciones li { display: flex; gap: var(--space-s); padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .recomendaciones p { margin: var(--space-3xs) 0 0; color: var(--color-ink-muted); }
    .refuerzo { display: grid; gap: var(--space-s); justify-items: start; }
    .refuerzo p { margin: 0; }
    .tenue { color: var(--color-ink-muted); }
    .base { margin-top: var(--space-xs); }
    .base summary { cursor: pointer; font-weight: 600; color: var(--color-primary-ink); margin-bottom: var(--space-xs); }
    .glosario { display: grid; gap: var(--space-2xs); margin: var(--space-xs) 0 0; }
    .glosario dt { font-weight: 600; }
    .glosario dd { margin: 0; color: var(--color-ink-muted); font-size: 0.9375rem; }
    .oficial { display: block; font-size: 0.8125rem; }
    .icono { display: grid; flex: none; place-items: center; width: 2.5rem; height: 2.5rem; border-radius: var(--radius-control); background: var(--color-primary-soft); color: var(--color-primary); }
    @media (max-width: 40rem) { .resultado { grid-template-columns: 1fr; } .dos { grid-template-columns: 1fr; } }
  `,
})
export class AlumnoActividadDetalleComponent {
  private readonly api = inject(AnaliticaService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly refuerzo = inject(RefuerzoService);
  private readonly alumno = inject(AlumnoService);
  protected readonly idParticipacion = Number(this.route.snapshot.paramMap.get('id'));
  protected readonly cupoRefuerzo = signal<number | null>(null);

  protected readonly datos = signal<AnaliticaEstudiante | null>(null);
  protected readonly error = signal(false);
  protected readonly enCurso = signal(false);
  protected readonly filtro = signal<FiltroRevision>(this.filtroInicial());

  protected readonly ejes = computed<BarItem[]>(() => (this.datos()?.desempeno_por_eje ?? []).map(e => ({
    id: e.id_eje, etiqueta: e.nombre_eje, valor: e.porcentaje_logro, detalle: textoAciertos(e.n_correctas, e.n_preguntas),
  })));
  protected readonly objetivos = computed<BarItem[]>(() => (this.datos()?.desempeno_por_oa ?? []).map(o => ({
    id: o.id_oa, etiqueta: o.nombre_sencillo || o.descripcion_oa, valor: o.porcentaje_logro, detalle: textoAciertos(o.n_correctas, o.n_preguntas),
  })));

  protected readonly fmt = formatearPorcentaje;
  protected readonly duracion = formatearDuracion;

  constructor() {
    this.cargar();
    // Solo para decir cuántas le quedan; si falla, la invitación se muestra igual.
    this.refuerzo.historial().subscribe({ next: h => this.cupoRefuerzo.set(h.cupo_restante), error: () => this.cupoRefuerzo.set(null) });
  }

  private filtroInicial(): FiltroRevision {
    const valor = this.route.snapshot.queryParamMap.get('estado');
    return FILTROS.includes(valor as FiltroRevision) ? (valor as FiltroRevision) : 'todas';
  }

  protected cargar(): void {
    this.error.set(false);
    this.enCurso.set(false);
    this.api.getAnaliticaParticipacion(this.idParticipacion).subscribe({
      next: d => this.datos.set(d),
      error: err => (err.status === 409 ? this.enCurso.set(true) : this.error.set(true)),
    });
  }

  /** Guarda la respuesta a «¿Te ayudó?». Si falla no molesta al estudiante: es opcional. */
  protected valorar(v: { idRecomendacion: number; indice: number; util: boolean }): void {
    this.alumno.valorarRecomendacion(v.idRecomendacion, v.indice, v.util).subscribe({ error: () => undefined });
  }

  protected cambiarFiltro(filtro: FiltroRevision): void {
    this.filtro.set(filtro);
    void this.router.navigate([], { relativeTo: this.route, queryParams: { estado: filtro }, queryParamsHandling: 'merge', replaceUrl: true });
  }

  protected ir(id: string): void {
    const reducido = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    document.getElementById(id)?.scrollIntoView({ behavior: reducido ? 'auto' : 'smooth', block: 'start' });
  }
}
