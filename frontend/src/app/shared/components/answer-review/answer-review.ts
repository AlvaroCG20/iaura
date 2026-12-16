import { rotuloNotaDocente } from '../../../core/i18n/etiquetas';
import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { RevisionPreguntaItem } from '../../../core/models/analitica.model';
import { IconComponent } from '../../ui/icon/icon';
import { MathTextComponent } from '../math-text/math-text';

/**
 * Revisión de una pregunta: enunciado, alternativas con la respuesta elegida y la correcta, objetivos asociados
 * y explicación validada. Si no hay explicación validada se dice, nunca se inventa una.
 */
@Component({
  selector: 'app-answer-review',
  imports: [MathTextComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (sinResponder(); as aviso) { <p class="aviso">{{ aviso }}</p> }

    <div class="enunciado"><app-math-text [text]="pregunta().enunciado" /></div>

    @if (pregunta().version_asignada; as v) {
      <details class="acordeon version">
        <summary>{{ esAlumno() ? 'Ver la versión adaptada que se te asignó' : 'Ver la versión contextualizada asignada' }}</summary>
        <div class="acordeon-cuerpo">
          <p class="nota">{{ v.nota }}</p>
          <app-math-text [text]="v.enunciado" />
          <ol>@for (a of v.alternativas; track a.id_alternativa) { <li><app-math-text [text]="a.texto" /></li> }</ol>
        </div>
      </details>
    }

    @if (pregunta().objetivos?.length) {
      <p class="oas">
        <span class="etiqueta">{{ esAlumno() ? 'Contenido que se evalúa:' : 'Objetivos de aprendizaje:' }}</span>
        @for (oa of pregunta().objetivos; track oa.id_oa) {
          @if (esAlumno()) { <span class="chip" [title]="oa.explicacion_sencilla || ''">{{ oa.nombre_sencillo || oa.eje }}</span> }
          @else { <span class="chip" [title]="oa.descripcion">{{ oa.codigo }} · {{ oa.eje }}</span> }
        }
      </p>
    }

    <ul class="alternativas" aria-label="Alternativas de la pregunta">
      @for (a of pregunta().alternativas ?? []; track a.id_alternativa; let i = $index) {
        <li [class.correcta]="a.es_correcta" [class.elegida]="a.id_alternativa === pregunta().id_alternativa_marcada">
          <span class="letra" aria-hidden="true">{{ letra(i) }}</span>
          <span class="texto"><app-math-text [text]="a.texto" /></span>
          <span class="marcas">
            @if (a.id_alternativa === pregunta().id_alternativa_marcada) { <span class="marca elegida-marca">{{ esAlumno() ? 'Tu respuesta' : 'Respuesta del estudiante' }}</span> }
            @if (a.es_correcta) { <span class="marca correcta-marca"><app-icon name="circle-check" [size]="14" /> Respuesta correcta</span> }
          </span>
          @if (a.nota) { <p class="confusion"><strong>{{ rotulo(a.nota_autor) }}:</strong> {{ a.nota }}</p> }
        </li>
      }
    </ul>

    @if (pregunta().explicacion; as e) {
      <section class="explicacion">
        <h4>Cómo se resuelve</h4>
        <app-math-text [text]="e.procedimiento" />
        <p class="nota">Explicación validada (versión {{ e.version }}) · Fuente: {{ e.fuente }}</p>
      </section>
    } @else {
      <p class="nota">{{ esAlumno() ? 'Aún estamos revisando la explicación de esta pregunta.' : 'Esta pregunta todavía no tiene una explicación validada.' }}</p>
    }

    @if (pregunta().procedencia) { <p class="nota procedencia">{{ pregunta().procedencia }}</p> }
  `,
  styles: `
    :host { display: grid; gap: var(--space-s); }
    p { margin: 0; }
    .enunciado { font-size: var(--step-1); line-height: 1.55; }
    .aviso { padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-warning); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .nota { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .oas { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); }
    .etiqueta { color: var(--color-ink-muted); font-size: 0.875rem; }
    .alternativas { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .alternativas li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: var(--space-xs); padding: var(--space-xs); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); }
    .confusion { grid-column: 2 / -1; color: var(--color-ink-muted); font-size: 0.8125rem; }
    .alternativas li.elegida { border-color: var(--color-primary); background: var(--color-primary-soft); }
    .alternativas li.correcta { border-color: var(--color-success); background: var(--color-success-soft); }
    .letra { display: grid; place-items: center; width: 1.75rem; height: 1.75rem; border-radius: var(--radius-pill); background: var(--color-surface-muted); color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 700; }
    .correcta .letra { background: var(--color-success); color: var(--color-on-primary); }
    .elegida:not(.correcta) .letra { background: var(--color-primary); color: var(--color-on-primary); }
    .texto { min-width: 0; overflow-wrap: anywhere; }
    .marcas { display: inline-flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--space-3xs); }
    .marca { display: inline-flex; align-items: center; gap: 0.25rem; padding: 0.0625rem var(--space-2xs); border-radius: var(--radius-pill); font-size: 0.75rem; font-weight: 700; white-space: nowrap; }
    .elegida-marca { background: var(--color-primary); color: var(--color-on-primary); }
    .correcta-marca { background: var(--color-success); color: var(--color-on-primary); }
    .explicacion { padding: var(--space-s); border-radius: var(--radius-control); background: var(--color-surface-muted); }
    .explicacion h4 { margin-bottom: var(--space-2xs); font-size: var(--step-0); }
    .version ol { margin: var(--space-2xs) 0 0; padding-left: 1.25rem; }
    @media (max-width: 36rem) { .alternativas li { grid-template-columns: auto minmax(0, 1fr); } .marcas { grid-column: 2; justify-content: flex-start; } }
  `,
})
export class AnswerReviewComponent {
  protected readonly rotulo = rotuloNotaDocente;
  readonly pregunta = input.required<RevisionPreguntaItem>();
  readonly perspectiva = input<'alumno' | 'docente'>('docente');
  /** Prueba en papel: una pregunta sin marcar está «en blanco» (no hay recorrido). */
  readonly papel = input(false);

  protected readonly esAlumno = computed(() => this.perspectiva() === 'alumno');
  protected readonly sinResponder = computed(() => {
    const estado = this.pregunta().estado;
    if (estado === 'Descubierta' && this.papel()) return this.esAlumno() ? 'Dejaste esta pregunta en blanco.' : 'Dejó esta pregunta en blanco.';
    if (estado === 'Descubierta') return this.esAlumno() ? 'Viste esta pregunta, pero no la respondiste.' : 'Vio la pregunta, pero no la respondió.';
    if (estado === 'No_Encontrada') return this.esAlumno() ? 'No llegaste a encontrar esta pregunta en el juego.' : 'No llegó a encontrar esta pregunta en el juego.';
    return '';
  });

  protected letra(indice: number): string { return String.fromCharCode(65 + indice); }
}
