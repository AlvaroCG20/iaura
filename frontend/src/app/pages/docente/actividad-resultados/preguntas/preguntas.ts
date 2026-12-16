import { ChangeDetectionStrategy, Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { PreguntaExplorable } from '../../../../core/models/exploracion.model';
import { AnaliticaService } from '../../../../core/services/analitica.service';
import { ChoiceDistributionComponent } from '../../../../shared/charts/choice-distribution/choice-distribution';
import { formatearPorcentaje, tonoPorLogro } from '../../../../shared/charts/logro';
import { AyudaAnalisisComponent } from './ayuda-analisis';
import { NotasErrorComponent } from './notas-error';
import { PasoAPasoComponent } from './paso-a-paso';
import { TransitionMatrixComponent } from '../../../../shared/charts/transition-matrix/transition-matrix';
import { MathTextComponent } from '../../../../shared/components/math-text/math-text';
import { CardComponent } from '../../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../../shared/ui/error-state/error-state';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../../shared/ui/status-pill/status-pill';
import { ActividadResultadosStore } from '../actividad-resultados.store';

/** Nivel 3 (curso): cómo respondió el grupo cada pregunta. */
@Component({
  selector: 'app-resultados-preguntas',
  imports: [CardComponent, MathTextComponent, StatusPillComponent, ChoiceDistributionComponent, TransitionMatrixComponent,
    SkeletonComponent, ErrorStateComponent, EmptyStateComponent, AyudaAnalisisComponent, PasoAPasoComponent, NotasErrorComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (store.curso(); as c) {
      <div class="maestro-detalle">
        <app-card titulo="Preguntas" descripcion="Elige una para ver cómo respondió el curso." [compacta]="true">
          <ul class="lista">
            @for (p of c.analisis_preguntas; track p.id_pregunta) {
              <li>
                <button type="button" [class.activa]="p.id_pregunta === seleccion()" [attr.aria-current]="p.id_pregunta === seleccion() ? 'true' : null" (click)="elegir(p.id_pregunta)">
                  <span class="cabeza"><strong>Pregunta {{ p.numero_pregunta ?? p.id_pregunta }}</strong><app-status-pill [texto]="fmt(p.tasa_acierto_pct) + ' de acierto'" [tono]="tono(p.tasa_acierto_pct)" /></span>
                  <span class="resumen"><app-math-text [text]="p.enunciado" /></span>
                  <span class="cifras num">{{ p.n_correctas }} correctas · {{ p.n_incorrectas }} incorrectas · {{ p.n_no_respondidas }} sin responder</span>
                </button>
              </li>
            }
          </ul>
        </app-card>

        <div class="detalle" aria-live="polite">
          @if (error()) {
            <app-error-state mensaje="No pudimos cargar el análisis de esta pregunta." (reintentar)="cargar()" />
          } @else if (cargando() || !detalle()) {
            @if (seleccion()) { <app-skeleton variante="chart" /> } @else { <app-empty-state titulo="Elige una pregunta" descripcion="Verás las alternativas que eligieron los estudiantes y dónde se concentran los errores." icono="list-checks" /> }
          } @else if (detalle(); as d) {
            <app-card [titulo]="'Pregunta ' + d.numero" [descripcion]="d.procedencia">
              <div class="enunciado"><app-math-text [text]="d.enunciado" /></div>
              @if (d.oas.length) {
                <p class="oas">
                  @for (o of d.oas; track o.id_oa) { <span class="chip" [title]="o.descripcion">{{ o.codigo }} · {{ o.eje }}</span> }
                </p>
              }
            </app-card>

            <app-card titulo="Alternativas elegidas" descripcion="Una respuesta final por estudiante; se incluyen las alternativas que nadie eligió."
              explicacion="Cuenta la alternativa final de cada estudiante considerado. No incluye lo que respondió antes de decidir su respuesta final.">
              <app-choice-distribution [alternativas]="d.alternativas" [total]="d.n_estudiantes" />
              <dl class="omisiones">
                <div><dt>Vieron la pregunta y no respondieron</dt><dd class="num">{{ d.omisiones.vista_sin_responder }}</dd></div>
                <div><dt>No encontraron la pregunta</dt><dd class="num">{{ d.omisiones.no_encontrada }}</dd></div>
                <div><dt>Sin entrega final</dt><dd class="num">{{ d.omisiones.sin_entrega }}</dd></div>
              </dl>
            </app-card>

            <details class="acordeon">
              <summary>Paso a paso de la pregunta</summary>
              <div class="acordeon-cuerpo">
                <app-paso-a-paso [idSesion]="store.idSesion()" [idPregunta]="d.id_pregunta" />
              </div>
            </details>

            <details class="acordeon">
              <summary>Notas para los estudiantes sobre cada alternativa</summary>
              <div class="acordeon-cuerpo">
                <app-notas-error [idSesion]="store.idSesion()" [idPregunta]="d.id_pregunta" />
              </div>
            </details>

            <details class="acordeon">
              <summary>Análisis avanzado: cambios de respuesta y tiempo</summary>
              <div class="acordeon-cuerpo avanzado">
                @if (c.es_papel) {
                  <p class="nota-metodo">Esta actividad fue en papel: no se registraron cambios de respuesta ni tiempos por pregunta.</p>
                } @else {
                <app-ayuda-analisis [detalle]="d" />
                <p class="nota-metodo">Esta información describe lo que registró el juego. Que alguien cambie de respuesta no demuestra por sí solo comprensión ni confusión.</p>
                <p><strong class="num">{{ d.cambios.estudiantes_con_cambios }}</strong> {{ d.cambios.estudiantes_con_cambios === 1 ? 'estudiante cambió' : 'estudiantes cambiaron' }} su respuesta, entre {{ d.cambios.determinables }} recorridos con orden confiable. Sin registro de interacción: {{ d.cambios.sin_telemetria }}. Orden no determinable: {{ d.cambios.indeterminados }}.</p>
                <app-transition-matrix [transiciones]="d.transiciones" [excluidos]="d.transiciones_excluidas" [describir]="true" />
                <p class="tiempo">
                  @if (d.tiempo.promedio === null) { Tiempo registrado: el juego no registró este dato para esta pregunta. }
                  @else { Tiempo registrado: {{ segundos(d.tiempo.promedio) }} segundos de promedio en {{ d.tiempo.n_registros }} registros. }
                </p>
                }
              </div>
            </details>
          }
        </div>
      </div>
    } @else {
      <app-skeleton variante="chart" />
    }
  `,
  styles: `
    :host { display: block; }
    .maestro-detalle { display: grid; grid-template-columns: minmax(18rem, 24rem) minmax(0, 1fr); gap: var(--space-m); align-items: start; }
    .lista { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; max-height: 70vh; overflow-y: auto; }
    .lista button { display: grid; gap: var(--space-3xs); width: 100%; padding: var(--space-xs); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); text-align: left; transition: border-color var(--dur-fast) var(--ease), background var(--dur-fast) var(--ease); }
    .lista button:hover { border-color: var(--color-border-strong); background: var(--color-surface-muted); }
    .lista button.activa { border-color: var(--color-primary); background: var(--color-primary-soft); }
    .cabeza { display: flex; align-items: center; justify-content: space-between; gap: var(--space-2xs); }
    .resumen { display: -webkit-box; overflow: hidden; color: var(--color-ink-muted); font-size: 0.875rem; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; }
    .cifras { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .detalle { display: grid; gap: var(--space-m); min-width: 0; }
    .enunciado { font-size: var(--step-1); line-height: 1.5; }
    .oas { display: flex; flex-wrap: wrap; gap: var(--space-2xs); margin: var(--space-s) 0 0; }
    .omisiones { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: var(--space-xs); margin: var(--space-s) 0 0; }
    .omisiones div { padding: var(--space-xs); border-radius: var(--radius-control); background: var(--color-surface-muted); }
    .omisiones dt { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .omisiones dd { margin: 0; font-size: var(--step-2); font-weight: 700; }
    .avanzado { display: grid; gap: var(--space-s); }
    .avanzado p { margin: 0; }
    .tiempo { color: var(--color-ink-muted); }
    @media (max-width: 56rem) { .maestro-detalle { grid-template-columns: 1fr; } .lista { max-height: 24rem; } }
  `,
})
export class PreguntasResultadosComponent {
  protected readonly store = inject(ActividadResultadosStore);
  private readonly api = inject(AnaliticaService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly params = toSignal(this.route.queryParamMap, { initialValue: this.route.snapshot.queryParamMap });
  private peticion?: Subscription;

  protected readonly fmt = formatearPorcentaje;
  /** 20,9 en vez de 20.884615…: un decimal y coma. */
  protected segundos(valor: number): string {
    return valor.toLocaleString('es-CL', { maximumFractionDigits: 1 });
  }
  protected readonly tono = tonoPorLogro;
  protected readonly detalle = signal<PreguntaExplorable | null>(null);
  protected readonly cargando = signal(false);
  protected readonly error = signal(false);

  /** La pregunta de la URL; si no hay, la de menor acierto, que es donde conviene empezar a mirar. */
  protected readonly seleccion = computed(() => {
    const enUrl = Number(this.params().get('pregunta'));
    const preguntas = this.store.curso()?.analisis_preguntas ?? [];
    if (enUrl && preguntas.some(p => p.id_pregunta === enUrl)) return enUrl;
    return [...preguntas].sort((a, b) => a.tasa_acierto_pct - b.tasa_acierto_pct)[0]?.id_pregunta ?? 0;
  });

  constructor() {
    effect(() => {
      const id = this.seleccion();
      this.store.incluirNoFinalizados();
      if (id) untracked(() => this.cargar());
    });
  }

  protected elegir(id: number): void {
    void this.router.navigate([], { relativeTo: this.route, queryParams: { pregunta: id }, replaceUrl: true });
  }

  protected cargar(): void {
    const id = this.seleccion();
    if (!id) return;
    this.peticion?.unsubscribe();
    this.cargando.set(true);
    this.error.set(false);
    this.peticion = this.api.getDetallePregunta(this.store.idSesion(), id, this.store.incluirNoFinalizados()).subscribe({
      next: d => { this.detalle.set(d); this.cargando.set(false); },
      error: () => { this.error.set(true); this.cargando.set(false); },
    });
  }
}
