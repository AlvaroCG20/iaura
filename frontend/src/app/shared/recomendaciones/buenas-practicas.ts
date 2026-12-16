import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { IndicadorPractica } from '../../core/models/analitica.model';
import { RecorridoPuntosComponent } from '../charts/recorrido-puntos/recorrido-puntos';
import { IconComponent } from '../ui/icon/icon';
import { LISTAS_VERIFICACION, ListaVerificacion } from './listas-verificacion';

const ETIQUETA_TONO: Record<IndicadorPractica['tono'], string> = {
  positivo: 'Lo que te funcionó',
  atencion: 'Para probar la próxima vez',
  neutro: 'Para tener en cuenta',
};
const SIGNIFICADO_PUNTO: Record<string, string> = { preguntas_sin_ver: 'sin ver', vista_sin_responder: 'sin responder' };

/**
 * Buenas prácticas sobre cómo se respondió, derivadas de los intentos que registró el juego. Son orientaciones:
 * no cambian el logro ni la prioridad y no miden comprensión. Todas parten cerradas y ninguna se destaca. Los indicadores nuevos traen «qué pasó / qué aprender /
 * qué hacer»; los antiguos (y los del curso) solo traen `detalle` y se muestran como texto.
 */
@Component({
  selector: 'app-buenas-practicas',
  imports: [IconComponent, RecorridoPuntosComponent, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (visibles().length) {
      <ul class="lista">
        @for (i of visibles(); track i.codigo) {
          @if (i.que_paso) {
            <li class="tarjeta" [class.positivo]="i.tono === 'positivo'">
              <details>
                <summary>
                  <span class="etiqueta">{{ etiqueta(i) }}</span>
                  <strong>{{ i.titulo }}</strong>
                </summary>
                <div class="contenido">
                  <p class="paso">{{ i.que_paso }}</p>
                  @if (i.que_aprender) { <p>{{ i.que_aprender }}</p> }
                  @if (marcadas(i); as m) {
                    <app-recorrido-puntos [total]="i.base" [marcadas]="m" [significado]="significado(i)" />
                  }
                  @if (i.evidencia?.length) {
                    <ul class="antes-despues" aria-label="Cómo cambió cada respuesta">
                      @for (e of i.evidencia; track e.numero) {
                        <li class="num">Pregunta {{ e.numero }}: {{ e.antes }} → {{ e.despues }}</li>
                      }
                    </ul>
                  }
                  @if (i.que_hacer) {
                    <p class="hacer"><strong>Para la próxima:</strong> {{ i.que_hacer }}</p>
                  }
                  @if (i.vista_antes) {
                    <p class="repetida">
                      {{ i.actividad_anterior ? 'Ya te apareció en «' + i.actividad_anterior + '».' : 'Ya te apareció en tu actividad anterior.' }}
                      ¿Lo probaste esta vez?
                    </p>
                  }
                  @if (lista(i); as l) {
                    <details class="pasos">
                      <summary>Ver pasos</summary>
                      <p class="titulo-lista">{{ l.titulo }}</p>
                      <ol>@for (paso of l.pasos; track $index) { <li>{{ paso }}</li> }</ol>
                    </details>
                  }
                  <details class="pasos">
                    <summary>Datos usados</summary>
                    <p class="base num">{{ i.n }} de {{ i.base }} {{ piePreguntas(i.preguntas) }}</p>
                  </details>
                </div>
              </details>
            </li>
          } @else {
            <li [class.positivo]="i.tono === 'positivo'">
              <span class="icono"><app-icon [name]="i.tono === 'positivo' ? 'circle-check' : 'info'" /></span>
              <div class="cuerpo">
                <strong>{{ i.titulo }}</strong>
                <p>{{ i.detalle }}</p>
                <span class="base num">{{ i.n }} de {{ i.base }} {{ piePreguntas(i.preguntas) }}</span>
                @if (enlacePreguntas() && i.preguntas.length) {
                  <a class="enlace" routerLink="../preguntas">Ver las preguntas</a>
                }
              </div>
            </li>
          }
        }
      </ul>
    } @else {
      <p class="vacio">{{ vacio() }}</p>
    }
    <p class="nota">Son observaciones sobre cómo se respondió, no una calificación: no cambian el logro ni la prioridad y no miden comprensión. Solo se muestran cuando el juego registró lo necesario.</p>
  `,
  styles: `
    :host { display: grid; gap: var(--space-s); }
    .lista { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    li { display: flex; gap: var(--space-s); padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    li.tarjeta { display: block; }
    summary { display: grid; gap: var(--space-3xs); cursor: pointer; }
    .etiqueta { color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 600; }
    .contenido { display: grid; gap: var(--space-xs); margin-top: var(--space-xs); }
    .paso { font-weight: 600; }
    .repetida { color: var(--color-ink-muted); font-size: 0.875rem; font-style: italic; }
    .enlace { font-size: 0.875rem; }
    .hacer { padding: var(--space-xs); border-radius: var(--radius-control); background: var(--color-surface); }
    .antes-despues { display: grid; gap: var(--space-3xs); margin: 0; padding: 0; list-style: none; }
    .antes-despues li { display: block; padding: 0; border: 0; background: none; font-size: 0.875rem; }
    .pasos > summary { color: var(--color-primary); font-size: 0.875rem; }
    .titulo-lista { font-weight: 600; margin-block: var(--space-2xs) var(--space-3xs); }
    ol { margin: 0; padding-left: 1.25rem; }
    .icono { display: grid; flex: none; place-items: center; width: 2.25rem; height: 2.25rem; border-radius: var(--radius-control); background: var(--color-primary-soft); color: var(--color-primary); }
    li.positivo .icono { background: var(--color-success-soft); color: var(--color-success-ink); }
    .cuerpo { display: grid; gap: var(--space-3xs); min-width: 0; }
    p { margin: 0; color: var(--color-ink); }
    .base { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .vacio { color: var(--color-ink-muted); }
    .nota { color: var(--color-ink-muted); font-size: 0.8125rem; }
  `,
})
export class BuenasPracticasComponent {
  readonly items = input.required<IndicadorPractica[]>();
  readonly vacio = input('No hay observaciones destacadas sobre cómo se respondió.');
  /** Curso: muestra solo los indicadores de un bloque («habitos» o «diseno»). Sin valor, todos. */
  readonly bloque = input<'habitos' | 'diseno' | null>(null);
  /** Docente: agrega «Ver las preguntas» (pestaña Preguntas del resultado) a los indicadores que citan preguntas. */
  readonly enlacePreguntas = input(false);

  protected readonly visibles = computed(() => {
    const b = this.bloque();
    return b ? this.items().filter(i => i.bloque === b) : this.items();
  });

  protected etiqueta(i: IndicadorPractica): string {
    return ETIQUETA_TONO[i.tono];
  }

  protected significado(i: IndicadorPractica): string {
    return SIGNIFICADO_PUNTO[i.codigo] ?? 'marcada';
  }

  /** Preguntas a dibujar como puntos vacíos; `null` cuando el indicador no tiene un recorrido que mostrar. */
  protected marcadas(i: IndicadorPractica): number[] | null {
    return i.codigo in SIGNIFICADO_PUNTO ? i.preguntas : null;
  }

  protected lista(i: IndicadorPractica): ListaVerificacion | null {
    return LISTAS_VERIFICACION[i.codigo === 'balance_de_cambios' && i.tono === 'positivo' ? 'balance_de_cambios_positivo' : i.codigo] ?? null;
  }

  /** «· pregunta 3», «· preguntas 4 y 9», «· preguntas 3, 7 y 12»; nada si no hay preguntas (indicadores de curso). */
  protected piePreguntas(preguntas: number[]): string {
    if (!preguntas.length) return '';
    const lista = preguntas.length === 1 ? `${preguntas[0]}` : `${preguntas.slice(0, -1).join(', ')} y ${preguntas[preguntas.length - 1]}`;
    return `· ${preguntas.length === 1 ? 'pregunta' : 'preguntas'} ${lista}`;
  }
}
