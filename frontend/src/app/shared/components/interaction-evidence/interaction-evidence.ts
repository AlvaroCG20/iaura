import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { EvidenciaInteraccionPregunta } from '../../../core/models/analitica.model';
import { IconComponent } from '../../ui/icon/icon';
import { SkeletonComponent } from '../../ui/skeleton/skeleton';
import { MathTextComponent } from '../math-text/math-text';

const ETIQUETAS: Record<EvidenciaInteraccionPregunta['clasificacion_transicion'], string> = {
  incorrecta_a_correcta: 'Cambió de una selección incorrecta a la respuesta correcta',
  correcta_a_incorrecta: 'Cambió de la respuesta correcta a una selección incorrecta',
  incorrecta_a_incorrecta: 'Cambió entre selecciones incorrectas',
  sin_cambio: 'La primera y la última selección coinciden; puede haber cambios intermedios',
  indeterminada: 'El orden de las selecciones no permite determinar la transición',
};

let contadorAyuda = 0;

/** Secuencia de eventos registrados de una pregunta: «Vio la pregunta → 28,8 → 72», con sus límites de lectura. */
@Component({
  selector: 'app-interaction-evidence',
  imports: [MathTextComponent, IconComponent, SkeletonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="evidencia" [attr.aria-label]="ariaLabel()">
      @if (loading()) {
        <app-skeleton variante="row" />
      } @else if (error()) {
        <p class="error" role="alert">{{ error() }}</p>
      } @else if (evidence(); as e) {
        <p class="resumen"><strong>{{ etiqueta() }}</strong></p>
        @if (e.eventos.length) {
          <ol class="cadena" aria-label="Secuencia de eventos registrados">
            @for (ev of e.eventos; track ev.id_evento; let ultimo = $last) {
              <li>
                <span class="paso" [class.vista]="ev.tipo_evento === 'pregunta_abierta'">
                  @if (ev.tipo_evento === 'pregunta_abierta') { Vio la pregunta }
                  @else { <app-math-text [text]="ev.seleccion?.texto_alternativa || 'Una alternativa'" /> }
                  @if (ev.duracion_segundos !== null) { <small class="num duracion"> · {{ ev.duracion_segundos }} s</small> }
                </span>
                @if (ev.segundo_reportado !== null && e.cobertura.orden_determinado) { <small class="num">en el minuto {{ minuto(ev.segundo_reportado) }}</small> }
                @if (!ultimo) { <app-icon name="arrow-right" [size]="14" /> }
              </li>
            }
          </ol>
        } @else {
          <p class="vacio">No se registraron eventos de interacción para esta pregunta.</p>
        }
        <aside class="ayuda">
          <button type="button" class="ayuda-boton" [attr.aria-expanded]="ayudaAbierta()" [attr.aria-controls]="idAyuda" (click)="ayudaAbierta.set(!ayudaAbierta())">
            <app-icon name="lightbulb" [size]="16" />
            <span>¿Qué es esta secuencia y cómo se lee?</span>
            <app-icon class="flecha" [class.girada]="ayudaAbierta()" name="chevron-down" [size]="16" />
          </button>
          @if (ayudaAbierta()) {
            <div class="ayuda-cuerpo" [id]="idAyuda">
              <p><strong>Qué es.</strong> Es el recorrido que hizo el estudiante en esta pregunta dentro del juego, en el orden en que ocurrió.
                Sirve para ver <em>cómo llegó</em> a su respuesta final: si acertó de inmediato, si dudó o si se corrigió.
                Puede ayudarte a conversar con el estudiante sobre esa pregunta.</p>
              <p><strong>Cómo leerla.</strong> Se lee de izquierda a derecha, siguiendo las flechas:</p>
              <ul>
                <li><span class="muestra vista">Vio la pregunta</span> el estudiante abrió la pregunta. El «· 12 s» es cuánto tiempo la tuvo abierta esa vez.</li>
                <li><span class="muestra">Una alternativa</span> el estudiante marcó esa alternativa. La <strong>última</strong> es la que dejó como respuesta final.</li>
                <li><em>«en el minuto 02:05»</em> es el momento de la partida en que ocurrió, contado desde que el estudiante empezó a jugar. No es una duración.</li>
              </ul>
              <p><strong>Ejemplo.</strong> «Vio la pregunta → 28,8 → 72» significa que abrió la pregunta, marcó primero 28,8 y después cambió a 72, que fue su respuesta final.</p>
              <p><strong>Ten en cuenta.</strong> Es una pista, no una nota: cambiar de respuesta no prueba que el estudiante no entienda ni que sí entienda.</p>
              @if (e.limitaciones.length) {
                <p class="limites-titulo">Sobre los datos de esta pregunta:</p>
                <ul>
                  @for (limite of e.limitaciones; track limite) { <li>{{ limite }}</li> }
                </ul>
              }
            </div>
          }
        </aside>
      }
    </section>
  `,
  styles: `
    :host { display: block; }
    .evidencia { display: grid; gap: var(--space-xs); }
    .resumen, .vacio, .error { margin: 0; }
    .error { color: var(--color-danger-ink); }
    .vacio { color: var(--color-ink-muted); }
    .cadena { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .cadena li { display: inline-flex; align-items: center; gap: var(--space-2xs); color: var(--color-ink-muted); }
    .paso { padding: var(--space-3xs) var(--space-xs); border: 1px solid var(--color-border-strong); border-radius: var(--radius-control); background: var(--color-surface); color: var(--color-ink); font-weight: 500; }
    .paso.vista { border-style: dashed; color: var(--color-ink-muted); font-weight: 400; }
    small { font-size: 0.75rem; }
    .duracion { color: var(--color-ink-muted); }
    .ayuda { border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface-muted); font-size: 0.875rem; }
    .ayuda-boton { display: flex; align-items: center; gap: var(--space-2xs); width: 100%; min-height: 2.5rem; padding: var(--space-2xs) var(--space-s); border: 0; background: transparent; color: var(--color-primary-ink); font-weight: 650; text-align: left; }
    .ayuda-boton span { flex: 1; }
    .flecha { transition: transform var(--dur-fast) var(--ease); }
    .flecha.girada { transform: rotate(180deg); }
    .ayuda-cuerpo { display: grid; gap: var(--space-xs); padding: 0 var(--space-s) var(--space-s); color: var(--color-ink); line-height: 1.5; }
    .ayuda-cuerpo p { margin: 0; max-width: 70ch; }
    .ayuda-cuerpo ul { display: grid; gap: var(--space-2xs); margin: 0; padding-left: 1.1rem; max-width: 70ch; }
    .limites-titulo { color: var(--color-ink-muted); font-weight: 600; }
    .muestra { display: inline-block; padding: 0 var(--space-2xs); border: 1px solid var(--color-border-strong); border-radius: var(--radius-control); background: var(--color-surface); font-weight: 500; }
    .muestra.vista { border-style: dashed; color: var(--color-ink-muted); font-weight: 400; }
  `,
})
export class InteractionEvidenceComponent {
  readonly ariaLabel = input.required<string>();
  readonly evidence = input<EvidenciaInteraccionPregunta | null>(null);
  readonly loading = input(false);
  readonly error = input('');

  /** La ayuda es opcional: empieza cerrada cada vez que se abre una secuencia. */
  protected readonly ayudaAbierta = signal(false);
  protected readonly idAyuda = `ayuda-secuencia-${++contadorAyuda}`;

  /** 44 → «00:44»; 125 → «02:05». Es el momento de la partida, no una duración. */
  protected minuto(segundos: number): string {
    const total = Math.max(0, Math.round(segundos));
    const mm = String(Math.floor(total / 60)).padStart(2, '0');
    const ss = String(total % 60).padStart(2, '0');
    return `${mm}:${ss}`;
  }

  protected readonly etiqueta = computed(() => {
    const e = this.evidence();
    return e ? ETIQUETAS[e.clasificacion_transicion] : '';
  });
}
