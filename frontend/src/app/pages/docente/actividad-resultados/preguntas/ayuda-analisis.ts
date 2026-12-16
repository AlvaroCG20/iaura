import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { PreguntaExplorable } from '../../../../core/models/exploracion.model';
import { IconComponent } from '../../../../shared/ui/icon/icon';

const CLAVE = 'iaura_ayuda_analisis_cerrada';

function plural(n: number, uno: string, varios: string): string {
  return `${n} ${n === 1 ? uno : varios}`;
}

function leerAbierta(): boolean {
  try { return localStorage.getItem(CLAVE) !== '1'; } catch { return true; }
}

/**
 * Ayuda guiada del análisis avanzado de una pregunta, pensada para quien nunca lo ha usado: explica en palabras simples
 * qué es cada parte y cómo leerla, y resume con los números de ESTA pregunta lo que muestran. Empieza abierta y recuerda
 * si la persona la cierra.
 */
@Component({
  selector: 'app-ayuda-analisis',
  imports: [IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="ayuda">
      <button type="button" class="boton" [attr.aria-expanded]="abierta()" aria-controls="ayuda-analisis-cuerpo" (click)="alternar()">
        <app-icon name="lightbulb" [size]="18" />
        <span>¿Cómo leer este análisis?</span>
        <app-icon class="flecha" [class.girada]="abierta()" name="chevron-down" [size]="16" />
      </button>

      @if (abierta()) {
        <div class="cuerpo" id="ayuda-analisis-cuerpo">
          <p>Arriba viste <strong>qué alternativa eligió cada estudiante al final</strong>. Este análisis agrega <strong>cómo llegó a esa respuesta</strong>:
            si acertó desde el principio, si dudó o se corrigió, y cuánto rato tuvo la pregunta abierta.</p>

          <p class="sub">En resumen, en esta pregunta</p>
          <ul class="lectura">
            @for (linea of lectura(); track $index) { <li>{{ linea }}</li> }
          </ul>

          <p class="sub">Cómo leer cada parte</p>
          <ol class="pasos">
            <li>
              <strong>La frase sobre los cambios de respuesta.</strong>
              Cuenta cuántos estudiantes cambiaron de alternativa al menos una vez antes de dejar su respuesta final.
              Pocos cambios suele indicar seguridad; muchos, dudas. Es solo una pista.
              <ul>
                <li><em>Con orden confiable:</em> solo se cuentan los estudiantes cuyas selecciones quedaron en un orden claro.</li>
                <li><em>Orden no determinable:</em> dos selecciones quedaron en el mismo segundo y no se sabe cuál fue primero; ese estudiante no se cuenta.</li>
                <li><em>Sin registro de interacción:</em> el juego no guardó datos de esa pregunta para ese estudiante.</li>
              </ul>
            </li>
            <li>
              <strong>La tabla de cuatro casillas.</strong>
              Cada <em>fila</em> es lo que el estudiante eligió <em>primero</em> y cada <em>columna</em>, lo que dejó <em>al final</em>.
              Cada casilla es un número de estudiantes, y juntas suman a todos los que se pudieron ubicar.
              <ul>
                <li><em>Empezó y terminó bien</em> (verde): la tenían clara.</li>
                <li><em>Empezó mal y terminó bien</em> (verde): se equivocaron y se corrigieron solos. Es buena señal.</li>
                <li><em>Empezó bien y terminó mal</em> (rojo): acertaron y luego cambiaron a una respuesta incorrecta. Si hay varios, puede ser que la pregunta confunda: conviene releer el enunciado.</li>
                <li><em>Empezó y terminó mal</em>: no lograron la respuesta. Si aquí hay muchos, el contenido probablemente necesita refuerzo; mira en «Alternativas elegidas» cuál incorrecta fue la más elegida.</li>
              </ul>
              La tabla compara solo la primera y la última respuesta: alguien pudo probar otras en el medio.
            </li>
            <li>
              <strong>El tiempo.</strong>
              Son los segundos que el estudiante tuvo la pregunta abierta, sumando todas las veces que volvió a ella. Quien nunca la abrió no cuenta como cero.
              El <em>promedio</em> es el valor típico y la <em>mediana</em> es el valor del medio: si son parecidos, no hay casos extremos.
              No es tiempo de trabajo (alguien pudo dejarla abierta y distraerse): úsalo para <strong>comparar preguntas entre sí</strong>, no como medida exacta.
            </li>
          </ol>

          <p class="no"><strong>Qué NO significa:</strong> no es una nota. Cambiar de respuesta no prueba que alguien comprenda ni que esté confundido.
            Y el juego puede no haber registrado todo lo que hizo cada estudiante.</p>
        </div>
      }
    </section>
  `,
  styles: `
    :host { display: block; }
    .ayuda { border: 1px solid var(--color-primary); border-radius: var(--radius-control); background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .boton { display: flex; align-items: center; gap: var(--space-2xs); width: 100%; min-height: 2.75rem; padding: var(--space-2xs) var(--space-s); border: 0; background: transparent; color: inherit; font-weight: 700; text-align: left; }
    .boton span { flex: 1; }
    .flecha { transition: transform var(--dur-fast) var(--ease); }
    .flecha.girada { transform: rotate(180deg); }
    .cuerpo { display: grid; gap: var(--space-xs); padding: 0 var(--space-s) var(--space-s); color: var(--color-ink); font-size: 0.9375rem; line-height: 1.5; }
    .cuerpo p { margin: 0; max-width: 70ch; }
    .sub { margin-top: var(--space-2xs); color: var(--color-primary-ink); font-weight: 700; }
    .lectura, .pasos, .pasos ul { margin: 0; padding-left: var(--space-m); }
    .lectura { display: grid; gap: var(--space-3xs); padding: var(--space-xs) var(--space-s) var(--space-xs) var(--space-l); border-radius: var(--radius-control); background: var(--color-surface); }
    .pasos { display: grid; gap: var(--space-xs); max-width: 70ch; }
    .pasos ul { display: grid; gap: var(--space-3xs); margin-top: var(--space-3xs); }
    .no { padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-warning); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-warning-soft); color: var(--color-warning-ink); }
  `,
})
export class AyudaAnalisisComponent {
  readonly detalle = input.required<PreguntaExplorable>();
  protected readonly abierta = signal(leerAbierta());

  /** Frases con los números de esta pregunta, escritas sin términos técnicos y sin atribuir causas. */
  protected readonly lectura = computed<string[]>(() => {
    const d = this.detalle();
    const t = d.transiciones;
    const cc = t['correcta_a_correcta'] ?? 0, ci = t['correcta_a_incorrecta'] ?? 0;
    const ic = t['incorrecta_a_correcta'] ?? 0, ii = t['incorrecta_a_incorrecta'] ?? 0;
    const lineas: string[] = [];

    if (cc + ci + ic + ii === 0) {
      lineas.push('Todavía no hay datos suficientes de la interacción de los estudiantes con esta pregunta.');
    } else {
      if (cc > 0) lineas.push(`${plural(cc, 'estudiante empezó y terminó', 'estudiantes empezaron y terminaron')} con la respuesta correcta.`);
      if (ic > 0) lineas.push(`${plural(ic, 'estudiante se equivocó primero y después se corrigió', 'estudiantes se equivocaron primero y después se corrigieron')}.`);
      lineas.push(ci === 0
        ? 'Nadie pasó de una respuesta correcta a una incorrecta.'
        : `${plural(ci, 'estudiante empezó con la correcta pero terminó con una incorrecta', 'estudiantes empezaron con la correcta pero terminaron con una incorrecta')}: puede ser duda o una pregunta que confunde.`);
      if (ii > 0) lineas.push(`${plural(ii, 'estudiante empezó y terminó', 'estudiantes empezaron y terminaron')} con una respuesta incorrecta.`);
    }

    const incorrectas = d.alternativas.map((a, i) => ({ a, i })).filter(x => !x.a.es_correcta && x.a.n_finales > 0)
      .sort((x, y) => y.a.n_finales - x.a.n_finales);
    if (incorrectas.length) {
      const { a, i } = incorrectas[0];
      lineas.push(`La alternativa incorrecta más elegida fue la ${String.fromCharCode(65 + i)} (${plural(a.n_finales, 'estudiante', 'estudiantes')}).`);
    }

    const c = d.cambios;
    if (c.determinables > 0) {
      lineas.push(c.estudiantes_con_cambios === 0
        ? 'Nadie cambió de respuesta.'
        : `${plural(c.estudiantes_con_cambios, 'estudiante cambió', 'estudiantes cambiaron')} de respuesta en algún momento.`);
    }
    const sinDatos = c.sin_telemetria + c.indeterminados;
    if (sinDatos > 0) {
      lineas.push(`${plural(sinDatos, 'estudiante no tiene', 'estudiantes no tienen')} datos suficientes para saber si cambiaron de respuesta.`);
    }

    if (d.tiempo.promedio !== null && d.tiempo.mediana !== null) {
      lineas.push(`Tuvieron la pregunta abierta unos ${Math.round(d.tiempo.promedio)} segundos en promedio; la mitad, ${Math.round(d.tiempo.mediana)} segundos o menos.`);
    }
    return lineas;
  });

  protected alternar(): void {
    const abrir = !this.abierta();
    this.abierta.set(abrir);
    try { localStorage.setItem(CLAVE, abrir ? '0' : '1'); } catch { /* sin almacenamiento: no se recuerda la preferencia */ }
  }
}
