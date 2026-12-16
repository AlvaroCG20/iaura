import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { PreguntaActividad } from '../../../../core/models/analitica.model';
import { AnaliticaService } from '../../../../core/services/analitica.service';
import { MathTextComponent } from '../../../../shared/components/math-text/math-text';
import { CardComponent } from '../../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../../shared/ui/error-state/error-state';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';

/** Las preguntas de la actividad, con su alternativa correcta: para revisarlas antes de abrirla o mientras está abierta. */
@Component({
  selector: 'app-preguntas-actividad',
  imports: [CardComponent, MathTextComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <app-card titulo="Preguntas de la actividad" descripcion="Así están las preguntas de esta actividad. La alternativa correcta está marcada; los estudiantes no la ven.">
      @if (error()) {
        <app-error-state mensaje="No pudimos cargar las preguntas." (reintentar)="cargar()" />
      } @else if (!preguntas()) {
        <app-skeleton variante="row" [cantidad]="3" />
      } @else if (preguntas()!.length === 0) {
        <app-empty-state titulo="Esta actividad no tiene preguntas" descripcion="Agrégalas desde el panel de administración." icono="list-checks" />
      } @else {
        <div class="lista">
          @for (p of preguntas(); track p.id_pregunta) {
            <details class="acordeon">
              <summary><strong>Pregunta {{ p.numero }}</strong>
                @if (p.objetivos.length) { <span class="oa">{{ p.objetivos.join(' · ') }}</span> }
                <span class="resumen"><app-math-text [text]="p.enunciado" /></span>
              </summary>
              <div class="acordeon-cuerpo">
                <p class="enunciado"><app-math-text [text]="p.enunciado" /></p>
                <ul class="alternativas">
                  @for (a of p.alternativas; track a.orden) {
                    <li [class.correcta]="a.es_correcta">
                      <span class="letra">{{ letra(a.orden) }}</span>
                      <app-math-text [text]="a.texto" />
                      @if (a.es_correcta) { <span class="marca">Correcta</span> }
                    </li>
                  }
                </ul>
              </div>
            </details>
          }
        </div>
      }
    </app-card>
  `,
  styles: `
    .lista { display: grid; gap: var(--space-2xs); }
    summary { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-xs); }
    .oa { font-size: 0.8125rem; color: var(--color-ink-muted); }
    .resumen { flex: 1 1 100%; display: -webkit-box; overflow: hidden; color: var(--color-ink-muted); font-weight: 400; font-size: 0.9375rem; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; }
    details[open] .resumen { display: none; }
    .enunciado { margin: 0 0 var(--space-xs); }
    .alternativas { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .alternativas li { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-xs); padding: var(--space-2xs) var(--space-xs); border: 1px solid var(--color-border); border-radius: var(--radius-control); }
    .alternativas li.correcta { border-color: var(--color-success); background: var(--color-surface-muted); }
    .letra { font-weight: 700; }
    .marca { margin-left: auto; font-size: 0.75rem; font-weight: 700; color: var(--color-success-ink); }
  `,
})
export class PreguntasActividadComponent {
  private readonly api = inject(AnaliticaService);

  readonly idSesion = input.required<number>();
  protected readonly preguntas = signal<PreguntaActividad[] | null>(null);
  protected readonly error = signal(false);

  constructor() { queueMicrotask(() => this.cargar()); }

  protected letra(orden: number): string { return String.fromCharCode(64 + orden); }

  protected cargar(): void {
    this.error.set(false);
    this.api.getPreguntasActividad(this.idSesion()).subscribe({ next: p => this.preguntas.set(p), error: () => this.error.set(true) });
  }
}
