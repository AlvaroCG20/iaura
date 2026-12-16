import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import { RefuerzoDocenteResumen } from '../../core/models/refuerzo.model';
import { RefuerzoService } from '../../core/services/refuerzo.service';
import { formatearPorcentaje } from '../charts/logro';
import { CardComponent } from '../ui/card/card';

/**
 * Resumen del refuerzo voluntario para el docente: solo cifras. Nunca muestra las preguntas ni las respuestas, y no
 * afecta el logro ni la prioridad del estudiante. Con `idUsuario` muestra solo la línea de ese estudiante.
 */
@Component({
  selector: 'app-refuerzo-docente',
  imports: [CardComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (resumen(); as r) {
      @if (idUsuario() !== null) {
        <p class="linea">
          <strong>Refuerzo voluntario:</strong>
          @if (estudiante(); as e) {
            creó {{ e.creadas }} {{ e.creadas === 1 ? 'actividad' : 'actividades' }} y finalizó {{ e.finalizadas }}@if (e.promedio_pct !== null) { (promedio {{ fmt(e.promedio_pct) }}) }.
          } @else { no ha creado actividades de refuerzo. }
        </p>
      } @else {
        <app-card titulo="Refuerzo voluntario" descripcion="Actividades de práctica que los estudiantes crearon por su cuenta a partir de esta actividad."
          explicacion="Es un apoyo opcional del estudiante: no cambia su logro ni su prioridad, y aquí solo ves cifras, no sus preguntas ni respuestas.">
          @if (r.n_actividades === 0) {
            <p class="vacio">Todavía ningún estudiante creó una actividad de refuerzo.</p>
          } @else {
            <ul class="cifras">
              <li><strong class="num">{{ r.n_estudiantes }}</strong> {{ r.n_estudiantes === 1 ? 'estudiante creó' : 'estudiantes crearon' }} refuerzo</li>
              <li><strong class="num">{{ r.n_finalizadas }}</strong> de {{ r.n_actividades }} {{ r.n_actividades === 1 ? 'actividad finalizada' : 'actividades finalizadas' }}</li>
              @if (r.promedio_pct !== null) { <li>Promedio de aciertos: <strong class="num">{{ fmt(r.promedio_pct) }}</strong></li> }
            </ul>
            <details>
              <summary>Ver por estudiante</summary>
              <div class="tabla-marco">
                <table class="tabla tabla-apilada">
                  <caption class="sr-only">Refuerzo voluntario por estudiante</caption>
                  <thead><tr><th scope="col">Estudiante</th><th scope="col" class="num-col">Creadas</th><th scope="col" class="num-col">Finalizadas</th><th scope="col" class="num-col">Promedio</th></tr></thead>
                  <tbody>
                    @for (e of r.estudiantes; track e.id_usuario) {
                      <tr>
                        <th scope="row" class="nombre" data-etiqueta="Estudiante">{{ e.nombre_usuario }}</th>
                        <td class="num-col num" data-etiqueta="Creadas">{{ e.creadas }}</td>
                        <td class="num-col num" data-etiqueta="Finalizadas">{{ e.finalizadas }}</td>
                        <td class="num-col num" data-etiqueta="Promedio">{{ e.promedio_pct === null ? '—' : fmt(e.promedio_pct) }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            </details>
          }
        </app-card>
      }
    }
  `,
  styles: `
    :host { display: block; }
    .linea { margin: 0; color: var(--color-ink-muted); }
    .vacio { margin: 0; color: var(--color-ink-muted); }
    .cifras { display: grid; gap: var(--space-3xs); margin: 0 0 var(--space-s); padding: 0; list-style: none; }
    details { margin-top: var(--space-xs); }
    summary { cursor: pointer; font-weight: 600; color: var(--color-primary-ink); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
  `,
})
export class RefuerzoDocenteComponent {
  private readonly api = inject(RefuerzoService);

  readonly idSesion = input.required<number>();
  readonly idUsuario = input<number | null>(null);

  protected readonly resumen = signal<RefuerzoDocenteResumen | null>(null);
  protected readonly estudiante = computed(() => this.resumen()?.estudiantes.find(e => e.id_usuario === this.idUsuario()) ?? null);
  protected readonly fmt = (v: number) => formatearPorcentaje(v);

  constructor() {
    // Es información complementaria: si no se puede cargar, simplemente no se muestra.
    queueMicrotask(() => this.api.resumenDocente(this.idSesion()).subscribe({ next: r => this.resumen.set(r), error: () => this.resumen.set(null) }));
  }
}
