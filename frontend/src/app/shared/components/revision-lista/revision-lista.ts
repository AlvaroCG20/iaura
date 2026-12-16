import { ChangeDetectionStrategy, Component, computed, input, model } from '@angular/core';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { RevisionPreguntaItem } from '../../../core/models/analitica.model';
import { EmptyStateComponent } from '../../ui/empty-state/empty-state';
import { StatusPillComponent } from '../../ui/status-pill/status-pill';
import { AnswerReviewComponent } from '../answer-review/answer-review';
import { MathTextComponent } from '../math-text/math-text';

export type FiltroRevision = 'todas' | 'correctas' | 'incorrectas' | 'sin_responder';

const COINCIDE: Record<FiltroRevision, (p: RevisionPreguntaItem) => boolean> = {
  todas: () => true,
  correctas: p => p.es_correcta,
  incorrectas: p => p.estado === 'Respondida_Incorrecta',
  sin_responder: p => p.estado === 'Descubierta' || p.estado === 'No_Encontrada',
};

/** Lista de preguntas con filtros por resultado; cada una se abre para ver su revisión completa. */
@Component({
  selector: 'app-revision-lista',
  imports: [AnswerReviewComponent, StatusPillComponent, MathTextComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="segmentado" role="group" aria-label="Filtrar preguntas por resultado">
      @for (f of filtros(); track f.id) {
        <button type="button" [attr.aria-pressed]="filtro() === f.id" (click)="filtro.set(f.id)">{{ f.etiqueta }} <span class="num">({{ f.cantidad }})</span></button>
      }
    </div>

    <div class="lista" aria-live="polite">
      @for (p of visibles(); track p.id_pregunta) {
        <details class="acordeon">
          <summary>
            <span class="cabeza">
              <strong>Pregunta {{ p.numero_pregunta ?? p.id_pregunta }}</strong>
              <app-status-pill [texto]="estado(p).texto" [tono]="estado(p).tono" />
            </span>
            <span class="resumen"><app-math-text [text]="p.enunciado" /></span>
          </summary>
          <div class="acordeon-cuerpo"><app-answer-review [pregunta]="p" [perspectiva]="perspectiva()" [papel]="papel()" /></div>
        </details>
      } @empty {
        <app-empty-state titulo="No hay preguntas en esta categoría" descripcion="Elige otro filtro para ver las demás." icono="list-checks" />
      }
    </div>
  `,
  styles: `
    :host { display: grid; gap: var(--space-s); }
    .lista { display: grid; gap: var(--space-2xs); }
    summary { align-items: flex-start; }
    summary .cabeza { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-xs); }
    summary { flex-wrap: wrap; }
    .resumen { flex: 1 1 100%; order: 3; display: -webkit-box; overflow: hidden; color: var(--color-ink-muted); font-weight: 400; font-size: 0.9375rem; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; }
    details[open] .resumen { display: none; }
  `,
})
export class RevisionListaComponent {
  readonly preguntas = input.required<RevisionPreguntaItem[]>();
  readonly perspectiva = input<'alumno' | 'docente'>('docente');
  readonly papel = input(false);
  readonly filtro = model<FiltroRevision>('todas');

  protected readonly filtros = computed(() => {
    const lista = this.preguntas();
    const cuenta = (f: FiltroRevision) => lista.filter(COINCIDE[f]).length;
    return [
      { id: 'todas' as const, etiqueta: 'Todas', cantidad: lista.length },
      { id: 'correctas' as const, etiqueta: 'Correctas', cantidad: cuenta('correctas') },
      { id: 'incorrectas' as const, etiqueta: 'Incorrectas', cantidad: cuenta('incorrectas') },
      { id: 'sin_responder' as const, etiqueta: 'Sin responder', cantidad: cuenta('sin_responder') },
    ];
  });

  protected readonly visibles = computed(() => this.preguntas().filter(COINCIDE[this.filtro()]));
  protected estado = (p: RevisionPreguntaItem) =>
    this.papel() && p.estado === 'Descubierta' ? { texto: 'En blanco', tono: 'warning' as const } : etiquetar('pregunta', p.estado);
}
