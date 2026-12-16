import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { EjercicioResultado, Refuerzo } from '../../../core/models/refuerzo.model';
import { BarItem, BarListComponent } from '../../../shared/charts/bar-list/bar-list';
import { formatearPorcentaje } from '../../../shared/charts/logro';
import { ProgressRingComponent } from '../../../shared/charts/progress-ring/progress-ring';
import { MathTextComponent } from '../../../shared/components/math-text/math-text';
import { formatearTiempo } from '../../../shared/refuerzo/cuenta-regresiva';
import { PasosResolucionComponent } from '../../../shared/refuerzo/pasos-resolucion';
import { CardComponent } from '../../../shared/ui/card/card';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { StatTileComponent } from '../../../shared/ui/stat-tile/stat-tile';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

const LETRAS = ['A', 'B', 'C', 'D'];

/** Resultados de una actividad de refuerzo: tu respuesta frente a la correcta y la resolución paso a paso, para comparar. */
@Component({
  selector: 'app-refuerzo-resultados',
  imports: [RouterLink, CardComponent, StatTileComponent, StatusPillComponent, ProgressRingComponent, BarListComponent,
    MathTextComponent, PasosResolucionComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="resumen" aria-labelledby="t-resumen">
      <h2 id="t-resumen" class="sr-only">Resumen de tu resultado</h2>
      <app-card [compacta]="true">
        <app-progress-ring [valor]="porcentaje()" leyenda="de aciertos" />
        <p class="pie">Respondiste bien {{ refuerzo().puntaje }} de {{ refuerzo().total }} ejercicios.</p>
      </app-card>
      <div class="tiles">
        <app-stat-tile etiqueta="Correctas" icono="circle-check" tono="success" [valor]="correctas()" [detalle]="'de ' + refuerzo().total + ' ejercicios'" />
        <app-stat-tile etiqueta="Para repasar" icono="target" tono="warning" [valor]="incorrectas()" detalle="respondidos con otra alternativa" />
        <app-stat-tile etiqueta="Sin responder" icono="clock" tono="neutral" [valor]="sinResponder()" detalle="los verás resueltos abajo" />
        @if (tiempo() !== null) { <app-stat-tile etiqueta="Tiempo usado" icono="timer" tono="neutral" [valor]="tiempo()!" /> }
      </div>
    </section>

    @if (porTema().length > 1) {
      <app-card titulo="Cómo te fue en cada tema" descripcion="Cada barra muestra cuántos ejercicios de ese tema respondiste bien.">
        <app-bar-list [items]="porTema()" etiqueta="Tu logro por tema" />
      </app-card>
    }

    <section aria-labelledby="t-revision">
      <h2 id="t-revision" class="titulo-seccion">Compara tus respuestas con la resolución</h2>
      <p class="nota-metodo">Abre cada ejercicio para ver tu respuesta, la correcta y cómo se resuelve paso a paso. Los ejercicios que debes repasar están abiertos.</p>
      <div class="lista">
        @for (e of resultados(); track e.numero) {
          <details class="ejercicio" [open]="!e.es_correcta">
            <summary>
              <span class="num-ejercicio">Ejercicio {{ e.numero }}</span>
              @if (e.tema) { <span class="tema">{{ e.tema }}</span> }
              <app-status-pill [texto]="estado(e).texto" [tono]="estado(e).tono" />
            </summary>
            <div class="cuerpo">
              <div class="enunciado"><app-math-text [text]="e.enunciado" /></div>
              <ul class="alternativas" aria-label="Alternativas del ejercicio">
                @for (a of e.alternativas; track $index) {
                  <li [class.correcta]="a.es_correcta" [class.elegida]="$index === e.respuesta_marcada">
                    <span class="letra" aria-hidden="true">{{ letra($index) }}</span>
                    <span class="texto"><app-math-text [text]="a.texto" /></span>
                    <span class="marcas">
                      @if ($index === e.respuesta_marcada) { <span class="marca elegida-marca">Tu respuesta</span> }
                      @if (a.es_correcta) { <span class="marca correcta-marca"><app-icon name="circle-check" [size]="14" /> Respuesta correcta</span> }
                    </span>
                  </li>
                }
              </ul>
              @if (e.respuesta_marcada === null) { <p class="sin-responder">No respondiste este ejercicio.</p> }
              <h3 class="subtitulo">Resolución paso a paso</h3>
              <app-pasos-resolucion [pasos]="e.pasos" [etiqueta]="'Resolución del ejercicio ' + e.numero" />
              @if (e.pregunta_origen) { <p class="origen">Basado en la pregunta {{ e.pregunta_origen }} de tu actividad.</p> }
            </div>
          </details>
        }
      </div>
    </section>

    <p class="aviso-ia"><app-icon name="sparkles" [size]="16" /> Generado con IA. Puede contener errores: si algo no te cuadra, consúltalo con tu docente.</p>
    <div class="acciones"><a class="btn btn-secondary" routerLink="/alumno/refuerzo">Volver a mi refuerzo</a></div>
  `,
  styles: `
    :host { display: grid; gap: var(--space-m); }
    .resumen { display: grid; grid-template-columns: minmax(12rem, 16rem) minmax(0, 1fr); gap: var(--space-m); }
    .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(13rem, 100%), 1fr)); gap: var(--space-m); }
    .pie { margin: var(--space-xs) 0 0; color: var(--color-ink-muted); text-align: center; font-size: 0.875rem; }
    .titulo-seccion { font-size: var(--step-2); margin: 0 0 var(--space-xs); }
    .lista { display: grid; gap: var(--space-xs); margin-top: var(--space-s); }
    .ejercicio { border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    summary { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-xs); padding: var(--space-s) var(--space-m); cursor: pointer; }
    .num-ejercicio { font-weight: 650; }
    .tema { color: var(--color-ink-muted); font-size: 0.9375rem; }
    .cuerpo { display: grid; gap: var(--space-s); padding: 0 var(--space-m) var(--space-m); }
    .enunciado { font-size: var(--step-0); line-height: 1.7; }
    .alternativas { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .alternativas li { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-xs); padding: var(--space-2xs) var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-control); }
    .alternativas li.correcta { border-color: var(--color-success); background: var(--color-success-soft); }
    .alternativas li.elegida:not(.correcta) { border-color: var(--color-danger); background: var(--color-danger-soft); }
    .letra { flex: none; display: grid; place-items: center; width: 1.75rem; height: 1.75rem; border-radius: 50%; background: var(--color-surface-muted); font-size: 0.875rem; font-weight: 650; }
    .texto { flex: 1; min-width: 0; line-height: 1.7; }
    .marcas { display: inline-flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .marca { display: inline-flex; align-items: center; gap: 0.25rem; padding: 0.125rem var(--space-xs); border-radius: var(--radius-pill); font-size: 0.8125rem; font-weight: 600; }
    .elegida-marca { background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .correcta-marca { background: var(--color-success-soft); color: var(--color-success-ink); }
    .sin-responder { margin: 0; color: var(--color-warning-ink); font-weight: 500; }
    .subtitulo { margin: var(--space-xs) 0 0; font-size: var(--step-0); }
    .origen { margin: 0; color: var(--color-ink-muted); font-size: 0.875rem; }
    .aviso-ia { display: flex; gap: var(--space-2xs); align-items: flex-start; margin: 0; color: var(--color-ink-muted); font-size: 0.875rem; }
    .acciones { display: flex; justify-content: flex-end; }
    @media (max-width: 40rem) { .resumen { grid-template-columns: 1fr; } }
  `,
})
export class RefuerzoResultadosComponent {
  readonly refuerzo = input.required<Refuerzo>();

  protected readonly resultados = computed(() => this.refuerzo().resultados ?? []);
  protected readonly correctas = computed(() => this.resultados().filter(e => e.es_correcta).length);
  protected readonly sinResponder = computed(() => this.resultados().filter(e => e.respuesta_marcada === null).length);
  protected readonly incorrectas = computed(() => this.resultados().length - this.correctas() - this.sinResponder());
  protected readonly porcentaje = computed(() => (this.refuerzo().total ? (100 * this.correctas()) / this.refuerzo().total : 0));
  protected readonly tiempo = computed(() => {
    const { iniciada_en, finalizada_en } = this.refuerzo();
    if (!iniciada_en || !finalizada_en) return null;
    return formatearTiempo((new Date(finalizada_en).getTime() - new Date(iniciada_en).getTime()) / 1000);
  });
  protected readonly porTema = computed<BarItem[]>(() => {
    const grupos = new Map<string, { bien: number; total: number }>();
    for (const e of this.resultados()) {
      const g = grupos.get(e.tema ?? 'Otros') ?? { bien: 0, total: 0 };
      g.total += 1;
      g.bien += e.es_correcta ? 1 : 0;
      grupos.set(e.tema ?? 'Otros', g);
    }
    return [...grupos.entries()].map(([tema, g]) => ({
      id: tema, etiqueta: tema, valor: (100 * g.bien) / g.total, detalle: `${g.bien} de ${g.total} ${g.total === 1 ? 'ejercicio' : 'ejercicios'}`,
    }));
  });

  protected readonly fmt = formatearPorcentaje;
  protected letra = (i: number) => LETRAS[i] ?? String(i + 1);
  protected estado(e: EjercicioResultado): { texto: string; tono: 'success' | 'danger' | 'warning' } {
    if (e.respuesta_marcada === null) return { texto: 'Sin responder', tono: 'warning' };
    return e.es_correcta ? { texto: 'Correcta', tono: 'success' } : { texto: 'Para repasar', tono: 'danger' };
  }
}
