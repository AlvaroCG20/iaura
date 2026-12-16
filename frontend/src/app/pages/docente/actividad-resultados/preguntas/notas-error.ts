import { rotuloNotaDocente } from '../../../../core/i18n/etiquetas';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { NotasError } from '../../../../core/models/exploracion.model';
import { AnaliticaService } from '../../../../core/services/analitica.service';
import { PermisosService } from '../../../../core/services/permisos.service';
import { MathTextComponent } from '../../../../shared/components/math-text/math-text';
import { CardComponent } from '../../../../shared/ui/card/card';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';

const MAX_NOTA = 300;

/**
 * Qué suele confundir quien elige cada alternativa incorrecta. Lo escribe el docente: es el único respaldo para decir,
 * en las recomendaciones, por qué alguien pudo equivocarse. Sin nota, la plataforma no afirma nada sobre el razonamiento.
 */
@Component({
  selector: 'app-notas-error',
  imports: [CardComponent, MathTextComponent, SkeletonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <app-card titulo="Qué suele confundir cada alternativa incorrecta"
      descripcion="Todos los estudiantes pueden ver las notas de cada alternativa, en su revisión y en sus recomendaciones. Sirven para ayudarlos a entender sus errores y aclarar sus dudas.">
      @if (cargando()) {
        <app-skeleton variante="text" [cantidad]="3" />
      } @else if (errorCarga()) {
        <p class="error" role="alert">No pudimos cargar las notas. <button type="button" class="btn btn-ghost btn-sm" (click)="cargar()">Reintentar</button></p>
      } @else if (!incorrectas().length) {
        <p class="nota">Esta pregunta no tiene alternativas incorrectas.</p>
      } @else {
        <p class="resumen">{{ conNota() }} de {{ incorrectas().length }} alternativas incorrectas tienen nota.</p>
        <p class="nota">Escríbelas en tono neutro y amable, sin reproches: las lee cualquier estudiante, también quien no eligió esa alternativa.</p>
        <ul class="alternativas">
          @for (a of incorrectas(); track a.id_alternativa) {
            <li>
              <div class="texto"><app-math-text [text]="a.texto" /></div>
              @if (!editando()) {
                <p class="valor" [class.vacia]="!a.nota">{{ a.nota || 'Sin nota' }}</p>
                @if (a.nota) { <p class="nota">{{ rotulo(a.autor) }}</p> }
              } @else {
                <label class="sr-only" [for]="'nota-' + idPregunta() + '-' + a.id_alternativa">Qué suele confundir quien elige esta alternativa</label>
                @if (sugeridas().has(a.id_alternativa)) { <p class="aviso-ia" role="note">Sugerencia de la IA: revísala y corrígela antes de guardar.</p> }
                <textarea class="field" rows="2" [id]="'nota-' + idPregunta() + '-' + a.id_alternativa" [value]="borrador()[a.id_alternativa]"
                  [attr.maxlength]="maximo" placeholder="Ej.: Suma los términos en vez de restarlos."
                  (input)="cambiar(a.id_alternativa, $any($event.target).value)"></textarea>
              }
            </li>
          }
        </ul>
        @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
        <div class="acciones">
          @if (!editando()) {
            <button type="button" class="btn btn-secondary" (click)="editar()">{{ conNota() ? 'Editar notas' : 'Escribir notas' }}</button>
          } @else {
            @if (autorizado) {
              <button type="button" class="btn btn-secondary" [disabled]="guardando() || sugiriendo()" (click)="sugerir()">{{ sugiriendo() ? 'Pensando…' : 'Sugerir con IA' }}</button>
            }
            <button type="button" class="btn btn-primary" [disabled]="guardando() || sugiriendo()" (click)="guardar()">{{ guardando() ? 'Guardando…' : 'Guardar notas' }}</button>
            <button type="button" class="btn btn-ghost" [disabled]="guardando()" (click)="cancelar()">Cancelar</button>
          }
        </div>
      }
    </app-card>
  `,
  styles: `
    :host { display: block; }
    .alternativas { display: grid; gap: var(--space-xs); margin: 0 0 var(--space-s); padding: 0; list-style: none; }
    li { display: grid; gap: var(--space-3xs); padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-control); }
    .texto { font-weight: 600; }
    .valor { margin: 0; color: var(--color-ink); }
    .valor.vacia, .nota, .resumen { color: var(--color-ink-muted); font-size: 0.875rem; }
    .resumen { margin: 0 0 var(--space-xs); }
    textarea { width: 100%; font: inherit; resize: vertical; }
    .error { margin: var(--space-xs) 0 0; color: var(--color-danger-ink); font-weight: 500; }
    .aviso-ia { margin: 0; color: var(--color-primary-ink); font-size: 0.8125rem; font-weight: 600; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-xs); }
  `,
})
export class NotasErrorComponent {
  readonly idSesion = input.required<number>();
  readonly idPregunta = input.required<number>();

  protected readonly rotulo = rotuloNotaDocente;
  protected readonly maximo = MAX_NOTA;
  private readonly api = inject(AnaliticaService);
  /** La IA solo la dispara el usuario autorizado, igual que el resto de la IA del docente. */
  protected readonly autorizado = inject(PermisosService).puedeContextualizarSync();
  protected readonly sugiriendo = signal(false);
  /** Alternativas cuyo texto vino de la IA y el docente aún no ha tocado. */
  protected readonly sugeridas = signal<ReadonlySet<number>>(new Set());
  protected readonly dato = signal<NotasError | null>(null);
  protected readonly cargando = signal(true);
  protected readonly errorCarga = signal(false);
  protected readonly editando = signal(false);
  protected readonly borrador = signal<Record<number, string>>({});
  protected readonly guardando = signal(false);
  protected readonly error = signal('');

  protected readonly incorrectas = computed(() => (this.dato()?.alternativas ?? []).filter(a => !a.es_correcta));
  protected readonly conNota = computed(() => this.incorrectas().filter(a => a.nota).length);

  constructor() {
    effect(() => {
      this.idSesion();
      this.idPregunta();
      untracked(() => { this.editando.set(false); this.cargar(); });
    });
  }

  protected cargar(): void {
    const pregunta = this.idPregunta();
    this.cargando.set(true);
    this.errorCarga.set(false);
    this.api.getNotasError(this.idSesion(), pregunta).subscribe({
      next: d => { if (pregunta === this.idPregunta()) { this.dato.set(d); this.cargando.set(false); } },
      error: () => { this.errorCarga.set(true); this.cargando.set(false); },
    });
  }

  protected editar(): void {
    this.borrador.set(Object.fromEntries(this.incorrectas().map(a => [a.id_alternativa, a.nota ?? ''])));
    this.error.set('');
    this.sugeridas.set(new Set());
    this.editando.set(true);
  }

  protected cambiar(id: number, valor: string): void {
    this.borrador.update(b => ({ ...b, [id]: valor }));
    this.sugeridas.update(s => new Set([...s].filter(x => x !== id)));
  }

  /** Pide un borrador a la IA y lo pone solo en las notas que están vacías: nunca pisa lo que escribió el docente. */
  protected sugerir(): void {
    this.sugiriendo.set(true);
    this.error.set('');
    this.api.sugerirNotasError(this.idSesion(), this.idPregunta()).subscribe({
      next: ({ sugerencias }) => {
        const nuevas: Record<number, string> = {};
        for (const [id, texto] of Object.entries(sugerencias)) {
          if (!(this.borrador()[Number(id)] ?? '').trim()) nuevas[Number(id)] = texto;
        }
        this.borrador.update(b => ({ ...b, ...nuevas }));
        this.sugeridas.set(new Set(Object.keys(nuevas).map(Number)));
        if (!Object.keys(nuevas).length) this.error.set('La IA no encontró errores claros para sugerir. Puedes escribir las notas tú.');
        this.sugiriendo.set(false);
      },
      error: () => { this.error.set('No pudimos generar sugerencias ahora. Puedes escribir las notas tú.'); this.sugiriendo.set(false); },
    });
  }

  protected cancelar(): void {
    this.editando.set(false);
    this.error.set('');
  }

  protected guardar(): void {
    this.guardando.set(true);
    this.error.set('');
    this.api.guardarNotasError(this.idSesion(), this.idPregunta(), this.borrador()).subscribe({
      next: d => { this.dato.set(d); this.guardando.set(false); this.editando.set(false); },
      error: (e: HttpErrorResponse) => {
        this.error.set(typeof e.error?.detail === 'string' ? e.error.detail : 'No pudimos guardar las notas. Inténtalo de nuevo.');
        this.guardando.set(false);
      },
    });
  }
}
