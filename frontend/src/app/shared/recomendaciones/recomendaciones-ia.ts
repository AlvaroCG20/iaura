import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, effect, input, output, signal, untracked } from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  DesempenoCursoPreguntaItem, FormatoRecomendacion, ItemRecomendacionIA, RecomendacionesIA, RevisionPreguntaItem,
} from '../../core/models/analitica.model';
import { etiquetar, rotuloNotaDocente, TonoEtiqueta } from '../../core/i18n/etiquetas';
import { PlanoCartesianoComponent } from '../charts/plano-cartesiano/plano-cartesiano';
import { ModeloAreaComponent } from '../charts/modelo-area/modelo-area';
import { MathTextComponent } from '../components/math-text/math-text';
import { VisorPasosComponent } from '../components/visor-pasos/visor-pasos';
import { IconComponent } from '../ui/icon/icon';
import { StatusPillComponent } from '../ui/status-pill/status-pill';
import { LISTAS_VERIFICACION, ListaVerificacion } from './listas-verificacion';

/** Distribución del curso en los tres tramos de logro (para el formato «diagnostico»). */
export interface DistribucionCurso { bajo_50: number; de_50_a_74: number; '75_o_mas': number }

/** Texto y tono de cada formato, para quien lo lee. */
const FORMATOS: Record<FormatoRecomendacion, { texto: string; tono: TonoEtiqueta; icono: 'lightbulb' | 'target' | 'list-checks' | 'circle-check' | 'users' | 'clipboard-list' | 'triangle-alert' | 'book-open' }> = {
  error: { texto: 'Entiende un error', tono: 'warning', icono: 'target' },
  concepto: { texto: 'Una idea clave', tono: 'primary', icono: 'book-open' },
  estrategia: { texto: 'Una estrategia', tono: 'success', icono: 'list-checks' },
  logro: { texto: 'Lo que ya lograste', tono: 'success', icono: 'circle-check' },
  diagnostico: { texto: 'Resumen del curso', tono: 'primary', icono: 'clipboard-list' },
  dificultad_comun: { texto: 'Dificultad común', tono: 'warning', icono: 'users' },
  grupo_apoyo: { texto: 'Grupo de apoyo', tono: 'primary', icono: 'users' },
  sugerencia_clase: { texto: 'Para la clase', tono: 'primary', icono: 'lightbulb' },
  revisar_pregunta: { texto: 'Revisar la pregunta', tono: 'warning', icono: 'triangle-alert' },
  logro_curso: { texto: 'Ya logrado', tono: 'success', icono: 'circle-check' },
};

interface Vista {
  item: ItemRecomendacionIA;
  etiqueta: { texto: string; tono: TonoEtiqueta };
  icono: string;
  etiquetasTema: string[];
  /** Pregunta del estudiante en que se apoya (formato «error»). */
  pregunta: RevisionPreguntaItem | null;
  pasos: string[];
  lista: ListaVerificacion | null;
  /** Pregunta del curso en que se apoya (formatos del docente). */
  preguntaCurso: DesempenoCursoPreguntaItem | null;
  /** Para el docente en el informe de un estudiante: ¿su error es el mismo que el del curso? */
  cruce: { comun: boolean; texto: string } | null;
  /** Notas del docente sobre las demás alternativas incorrectas: el estudiante pudo dudar de cualquiera. */
  otrasNotas: { texto: string; nota: string; autor?: string | null }[];
}

/** Desde cuántos estudiantes una misma alternativa incorrecta se considera una confusión del curso (igual que un grupo de apoyo). */
const MIN_CONFUSION_COMUN = 3;

/**
 * Recomendaciones redactadas por IA. Siempre se rotulan como generadas por IA y con su fecha.
 *
 * Todas son compactas, parten cerradas y se despliegan. Lo que acompaña al texto
 * (la pregunta, lo que se eligió, el paso a paso, las cifras del curso) sale de los datos de la actividad, no de la IA.
 * Las recomendaciones anteriores al rediseño no traen formato y se dibujan como texto simple.
 */
@Component({
  selector: 'app-recomendaciones-ia',
  imports: [DatePipe, RouterLink, IconComponent, StatusPillComponent, MathTextComponent, VisorPasosComponent, PlanoCartesianoComponent, ModeloAreaComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <p class="origen">
      <app-icon name="sparkles" [size]="16" />
      <span>Generado con IA a partir de {{ origen() }} · {{ datos().generado_en | date: 'dd-MM-yyyy' }}</span>
    </p>
    <ul class="lista">
      @for (v of vistas(); track $index) {
        <li>
          <details [open]="estaAbierta($index)" (toggle)="alternar($index, $any($event.target).open)">
            <summary>
              <span class="icono"><app-icon [name]="$any(v.icono)" /></span>
              <span class="encabezado">
                <strong>{{ v.item.titulo }}</strong>
                <app-status-pill [texto]="v.etiqueta.texto" [tono]="v.etiqueta.tono" />
              </span>
              <app-icon class="flecha" name="chevron-down" [size]="18" />
            </summary>

            <div class="cuerpo">
              @if (v.item.formato !== 'sugerencia_clase') { <p>{{ v.item.mensaje }}</p> }

              @if (v.pregunta; as p) {
                <section class="pregunta" [attr.aria-label]="'Pregunta ' + p.numero_pregunta">
                  <h4>Pregunta {{ p.numero_pregunta }}</h4>
                  <div class="enunciado"><app-math-text [text]="p.enunciado" /></div>
                  @if (p.visual; as grafico) {
                    @if (grafico.plantilla === 'plano_rectas') { <app-plano-cartesiano [visual]="grafico" /> }
                    @else { <app-modelo-area [visual]="grafico" /> }
                  }
                  @if (p.texto_alternativa_marcada) {
                    <p class="eleccion"><span class="marca tu">Tu respuesta</span> <app-math-text [text]="p.texto_alternativa_marcada" /></p>
                  }
                  @if (p.texto_alternativa_correcta) {
                    <p class="eleccion"><span class="marca ok">Correcta</span> <app-math-text [text]="p.texto_alternativa_correcta" /></p>
                  }
                </section>
                @if (v.cruce; as c) { <p class="cruce" [class.comun]="c.comun"><strong>{{ c.comun ? 'Dificultad del curso' : 'Error individual' }}.</strong> {{ c.texto }}</p> }
                @if (p.nota_error_elegida) {
                  <p class="confusion"><strong>{{ rotulo(p.nota_error_autor_elegida) }}:</strong> {{ p.nota_error_elegida }}</p>
                }
                @if (v.otrasNotas.length) {
                  <section class="otras" aria-label="Qué suele confundirse en las otras alternativas">
                    <h4>Si dudaste de otra alternativa</h4>
                    <ul>@for (n of v.otrasNotas; track n.texto) { <li><app-math-text [text]="n.texto" /> <span><strong>{{ rotulo(n.autor) }}:</strong> {{ n.nota }}</span></li> }</ul>
                  </section>
                }
                @if (v.pasos.length) {
                  <app-visor-pasos [pasos]="v.pasos" etiqueta="Cómo se resuelve paso a paso" />
                } @else {
                  <p class="nota">Aún estamos revisando la explicación de esta pregunta.</p>
                }
              }

              @if (v.lista; as l) {
                <section class="verificacion" [attr.aria-label]="l.titulo">
                  <h4>{{ l.titulo }}</h4>
                  <ul>
                    @for (paso of l.pasos; track $index) {
                      <li><label><input type="checkbox" /> <span>{{ paso }}</span></label></li>
                    }
                  </ul>
                </section>
              }

              @if (v.item.formato === 'sugerencia_clase') {
                <dl class="clase">
                  <dt>Objetivo</dt><dd>{{ v.item.objetivo }}</dd>
                  <dt>Actividad</dt><dd>{{ v.item.actividad }}</dd>
                  <dt>Cómo comprobar</dt><dd>{{ v.item.comprobacion }}</dd>
                </dl>
              }

              @if (v.item.formato === 'grupo_apoyo') {
                <section class="evidencia" aria-label="Grupo de apoyo">
                  <h4>{{ v.item.estudiantes?.length ?? 0 }} {{ v.item.estudiantes?.length === 1 ? 'estudiante' : 'estudiantes' }}</h4>
                  @if (v.item.grupo_que) { <p class="cifras">Comparten esto: <app-math-text [text]="v.item.grupo_que" />.</p> }
                  <p><strong>Actividad para este grupo:</strong> {{ v.item.actividad }}</p>
                  @if (v.item.estudiantes?.length) {
                    <details class="quienes">
                      <summary>Ver quiénes son</summary>
                      <ul>
                        @for (e of v.item.estudiantes; track e.id_usuario) {
                          <li>@if (idSesion() !== null) { <a class="enlace" [routerLink]="['/docente/sesiones', idSesion(), 'alumnos', e.id_usuario]">{{ e.nombre_usuario }}</a> } @else { {{ e.nombre_usuario }} }</li>
                        }
                      </ul>
                    </details>
                  }
                </section>
              }

              @if (v.preguntaCurso; as pc) {
                <section class="evidencia" [attr.aria-label]="'Evidencia de la pregunta ' + pc.numero_pregunta">
                  <h4>Pregunta {{ pc.numero_pregunta }} · {{ pc.tasa_acierto_pct }} % de acierto</h4>
                  <p class="cifras">{{ pc.n_correctas }} acertaron · {{ pc.n_incorrectas }} se equivocaron · {{ pc.n_no_respondidas }} sin responder</p>
                  @if (pc.texto_distractor_mas_frecuente) {
                    <p class="eleccion"><span class="marca tu">Más elegida entre las incorrectas</span> <app-math-text [text]="pc.texto_distractor_mas_frecuente" /></p>
                  }
                  @if (pc.n_distractor) { <p class="cifras">{{ pc.n_distractor }} {{ pc.n_distractor === 1 ? 'eligió' : 'eligieron' }} esa alternativa.</p> }
                  @if (pc.nota_distractor) { <p class="confusion"><strong>Tu nota:</strong> {{ pc.nota_distractor }}</p> }
                  @if (enlazarPreguntas()) {
                    <a class="enlace" [routerLink]="['../preguntas']" [queryParams]="{ pregunta: pc.id_pregunta }">Ver la pregunta y su detalle</a>
                  }
                </section>
              }

              @if (v.item.formato === 'diagnostico' && distribucion(); as d) {
                <p class="distribucion" aria-label="Cómo se reparte el curso">
                  <app-status-pill [texto]="d['75_o_mas'] + ' Logrado'" tono="success" />
                  <app-status-pill [texto]="d.de_50_a_74 + ' Necesita refuerzo'" tono="warning" />
                  <app-status-pill [texto]="d.bajo_50 + ' Por reforzar'" tono="danger" />
                </p>
              }

              @if (v.etiquetasTema.length) {
                <span class="codigos"><span class="sr-only">Temas relacionados: </span>@for (t of v.etiquetasTema; track t) { <span class="chip">{{ t }}</span> }</span>
              }

              @if (valorable()) {
                <div class="valoracion" role="group" aria-label="¿Te ayudó esta recomendación?">
                  <span>¿Te ayudó?</span>
                  <button type="button" class="btn btn-ghost btn-sm" [class.elegido]="votos()[$index] === true" [attr.aria-pressed]="votos()[$index] === true" (click)="valorar($index, true)">Sí</button>
                  <button type="button" class="btn btn-ghost btn-sm" [class.elegido]="votos()[$index] === false" [attr.aria-pressed]="votos()[$index] === false" (click)="valorar($index, false)">No</button>
                  @if (votos()[$index] !== undefined) { <span class="gracias" role="status">¡Gracias!</span> }
                </div>
              }

              @if (puenteRefuerzo() && v.item.tipo === 'refuerzo') {
                <a class="btn btn-secondary btn-sm accion" [routerLink]="puenteRefuerzo()!.ruta" [queryParams]="puenteRefuerzo()!.params">
                  <app-icon name="dumbbell" [size]="16" /> Practicar este tema
                </a>
              }
            </div>
          </details>
        </li>
      }
    </ul>
  `,
  styles: `
    :host { display: grid; gap: var(--space-s); }
    .origen { display: inline-flex; align-items: center; gap: var(--space-2xs); margin: 0; color: var(--color-primary-ink); font-size: 0.875rem; font-weight: 500; }
    .lista { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    li { border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    summary { display: flex; align-items: center; gap: var(--space-s); padding: var(--space-s); cursor: pointer; list-style: none; }
    summary::-webkit-details-marker { display: none; }
    summary:focus-visible { outline: 2px solid var(--color-primary); outline-offset: -2px; border-radius: var(--radius-card); }
    .icono { display: grid; flex: none; place-items: center; width: 2.5rem; height: 2.5rem; border-radius: var(--radius-control); background: var(--color-primary-soft); color: var(--color-primary); }
    .encabezado { display: flex; flex: 1; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); min-width: 0; }
    .flecha { color: var(--color-ink-muted); transition: transform 160ms ease; }
    details[open] .flecha { transform: rotate(180deg); }
    .cuerpo { display: grid; gap: var(--space-xs); padding: 0 var(--space-s) var(--space-s); }
    details[open] .cuerpo { animation: abrir 160ms ease-out; }
    p { margin: 0; color: var(--color-ink); }
    h4 { margin: 0 0 var(--space-3xs); font-size: var(--step-0); }
    .pregunta, .evidencia, .verificacion, .clase { display: grid; gap: var(--space-2xs); padding: var(--space-s); border-radius: var(--radius-control); background: var(--color-surface-muted); }
    .enunciado { font-size: var(--step-0); line-height: 1.55; }
    .eleccion { display: flex; flex-wrap: wrap; align-items: baseline; gap: var(--space-2xs); }
    .marca { padding: 0.0625rem var(--space-2xs); border-radius: var(--radius-pill); font-size: 0.75rem; font-weight: 700; color: var(--color-on-primary); }
    .marca.tu { background: var(--color-primary); }
    .marca.ok { background: var(--color-success); }
    .nota, .cifras { color: var(--color-ink-muted); font-size: 0.875rem; }
    .verificacion ul { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .verificacion li { border: 0; background: none; }
    .verificacion label { display: flex; align-items: flex-start; gap: var(--space-xs); cursor: pointer; }
    .verificacion input { margin-top: 0.3rem; accent-color: var(--color-primary); }
    .clase { grid-template-columns: auto 1fr; gap: var(--space-2xs) var(--space-s); margin: 0; }
    .clase dt { font-weight: 700; color: var(--color-ink-muted); }
    .clase dd { margin: 0; }
    .distribucion { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .codigos { display: flex; flex-wrap: wrap; gap: var(--space-3xs); }
    .enlace { color: var(--color-primary-ink); font-weight: 600; }
    .confusion { padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-warning); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .cruce { padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-border-strong); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-surface-muted); }
    .cruce.comun { border-left-color: var(--color-warning); background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .otras { display: grid; gap: var(--space-2xs); }
    .otras h4 { margin: 0; font-size: var(--step--1); }
    .otras ul { display: grid; gap: var(--space-2xs); margin: 0; padding-left: var(--space-m); }
    .otras li span { color: var(--color-ink-muted); }
    .quienes summary { cursor: pointer; font-weight: 600; color: var(--color-primary-ink); }
    .quienes ul { display: flex; flex-wrap: wrap; gap: var(--space-2xs) var(--space-s); margin: var(--space-2xs) 0 0; padding: 0; list-style: none; }
    .quienes li { border: 0; background: none; }
    .valoracion { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); color: var(--color-ink-muted); font-size: 0.875rem; }
    .valoracion .elegido { border-color: var(--color-primary); background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .gracias { color: var(--color-success-ink); font-weight: 600; }
    .accion { justify-self: start; }
    @keyframes abrir { from { opacity: 0; transform: translateY(-2px); } to { opacity: 1; transform: none; } }
    @media (prefers-reduced-motion: reduce) { .cuerpo, .flecha { animation: none; transition: none; } }
    @media (max-width: 36rem) { .clase { grid-template-columns: 1fr; } }
  `,
})
export class RecomendacionesIaComponent {
  readonly datos = input.required<RecomendacionesIA>();
  /** Para quién se redactan: cambia los nombres de los tipos y la frase de origen. */
  readonly audiencia = input<'estudiante' | 'curso'>('estudiante');
  /** Frase que completa "a partir de …", por ejemplo "tus resultados" o "los resultados de este estudiante". */
  readonly origen = input('tus resultados');
  /** Revisión de respuestas del estudiante: de aquí salen la pregunta, lo que eligió y el paso a paso. */
  readonly revision = input<RevisionPreguntaItem[]>([]);
  /** Preguntas del curso con su acierto y la alternativa incorrecta más elegida (formatos del docente). */
  readonly preguntasCurso = input<DesempenoCursoPreguntaItem[]>([]);
  readonly distribucion = input<DistribucionCurso | null>(null);
  /** Si se indica, el estudiante ve «Practicar este tema», que lleva al formulario de refuerzo de esta actividad. */
  readonly idParticipacion = input<number | null>(null);
  /** Solo en la pantalla del curso: las preguntas tienen su propia pestaña hermana. */
  readonly enlazarPreguntas = input(false);
  /** Actividad que se está mirando; permite enlazar a cada estudiante de un grupo de apoyo. */
  readonly idSesion = input<number | null>(null);
  /** El estudiante puede responder «¿Te ayudó?» (solo en su propia pantalla; el docente no valora). */
  readonly valorable = input(false);
  /** Avisa la respuesta para que quien tiene el servicio la guarde. */
  readonly valoracion = output<{ idRecomendacion: number; indice: number; util: boolean }>();

  /** Respuestas a «¿Te ayudó?»: parten de lo ya guardado y se actualizan al instante al responder. */
  protected readonly rotulo = rotuloNotaDocente;
  protected readonly votos = signal<Record<number, boolean>>({});

  /** Qué recomendaciones están abiertas. Todas parten cerradas; lo que la persona abre o cierra se respeta. */
  private readonly manuales = signal<Record<number, boolean>>({});
  protected estaAbierta(i: number): boolean { return this.manuales()[i] ?? false; }
  protected alternar(i: number, abierta: boolean): void {
    if (abierta !== this.estaAbierta(i)) this.manuales.update(m => ({ ...m, [i]: abierta }));
  }

  constructor() {
    effect(() => { const guardadas = this.datos().valoraciones ?? {}; untracked(() => this.votos.set({ ...guardadas })); });
  }

  protected valorar(indice: number, util: boolean): void {
    const id = this.datos().id_recomendacion;
    if (id == null) return;
    this.votos.update(v => ({ ...v, [indice]: util }));
    this.valoracion.emit({ idRecomendacion: id, indice, util });
  }

  protected readonly puenteRefuerzo = computed(() => this.idParticipacion() === null || this.audiencia() !== 'estudiante'
    ? null : { ruta: ['/alumno/refuerzo/nuevo'], params: { participacion: this.idParticipacion() } });

  protected readonly vistas = computed<Vista[]>(() => this.datos().items.map((item, i) => {
    const formato = item.formato && item.formato in FORMATOS ? item.formato : null;
    const etiqueta = formato ? FORMATOS[formato] : etiquetar(this.audiencia() === 'curso' ? 'recomendacionCurso' : 'recomendacionEstudiante', item.tipo);
    const pregunta = this.audiencia() === 'estudiante' && item.ancla != null
      ? this.revision().find(r => r.numero_pregunta === item.ancla) ?? null : null;
    return {
      item, etiqueta, icono: formato ? FORMATOS[formato].icono : 'lightbulb',
      etiquetasTema: this.etiquetasDe(item),
      pregunta,
      pasos: pregunta?.explicacion?.procedimiento ? pasosDe(pregunta.explicacion.procedimiento) : [],
      lista: item.formato === 'estrategia' && item.indicador ? LISTAS_VERIFICACION[item.indicador] ?? null : null,
      preguntaCurso: this.audiencia() === 'curso' && item.ancla != null
        ? this.preguntasCurso().find(p => p.numero_pregunta === item.ancla) ?? null : null,
      cruce: this.cruzar(pregunta),
      otrasNotas: (pregunta?.alternativas ?? []).filter(a => a.nota && !a.es_correcta && a.id_alternativa !== pregunta?.id_alternativa_marcada)
        .map(a => ({ texto: a.texto, nota: a.nota!, autor: a.nota_autor })),
    };
  }));

  /**
   * Distingue un error individual de una dificultad del curso. Solo se calcula cuando quien mira recibe los datos del
   * curso (el docente, en el informe de un estudiante): compara la alternativa que eligió con la incorrecta más elegida.
   */
  private cruzar(pregunta: RevisionPreguntaItem | null): { comun: boolean; texto: string } | null {
    if (!pregunta || !this.preguntasCurso().length || pregunta.es_correcta || pregunta.id_alternativa_marcada == null) return null;
    const pc = this.preguntasCurso().find(p => p.id_pregunta === pregunta.id_pregunta);
    if (!pc) return null;
    const n = pc.n_distractor ?? 0;
    if (pc.id_distractor_mas_frecuente === pregunta.id_alternativa_marcada && n >= MIN_CONFUSION_COMUN) {
      return { comun: true, texto: `Coincide con la dificultad común de la pregunta ${pregunta.numero_pregunta}: ${n} estudiantes eligieron la misma alternativa.` };
    }
    return { comun: false, texto: `Error individual: en la pregunta ${pregunta.numero_pregunta}, esta alternativa no es la más elegida por el curso.` };
  }

  /**
   * El estudiante ve solo el nombre sencillo del tema, nunca el código del currículo. El docente conoce los códigos,
   * así que se le muestran con su nivel (los códigos se repiten entre cursos) junto al nombre.
   */
  private etiquetasDe(item: ItemRecomendacionIA): string[] {
    if (this.audiencia() === 'curso' && item.objetivos?.length) {
      return item.objetivos.map(o => [o.codigo, o.nivel, o.nombre].filter(Boolean).join(' · '));
    }
    return item.temas ?? [];
  }
}

/** El paso a paso se guarda con un paso por línea. */
function pasosDe(procedimiento: string): string[] {
  return procedimiento.split('\n').map(l => l.trim()).filter(Boolean);
}
