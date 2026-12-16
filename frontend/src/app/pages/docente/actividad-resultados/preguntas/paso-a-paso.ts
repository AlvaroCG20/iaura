import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { ExplicacionPregunta } from '../../../../core/models/exploracion.model';
import { AnaliticaService } from '../../../../core/services/analitica.service';
import { MathTextComponent } from '../../../../shared/components/math-text/math-text';
import { CardComponent } from '../../../../shared/ui/card/card';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../../shared/ui/status-pill/status-pill';

/**
 * Paso a paso de una pregunta. Es el modelo del refuerzo con IA: cada ejercicio nuevo que se le crea a un estudiante
 * imita este método con otros números y otro contexto. Si el docente no lo escribió, la IA redacta un borrador al
 * generar el primer refuerzo; el docente puede corregirlo aquí y pasa a ser el oficial.
 */
@Component({
  selector: 'app-paso-a-paso',
  imports: [CardComponent, MathTextComponent, StatusPillComponent, SkeletonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <app-card titulo="Paso a paso de esta pregunta"
      descripcion="Los refuerzos con IA de tus estudiantes copian este método: mismo tipo de ejercicio, con otros números y otro contexto.">
      @if (cargando()) {
        <app-skeleton variante="text" [cantidad]="3" />
      } @else if (errorCarga()) {
        <p class="error" role="alert">No pudimos cargar el paso a paso. <button type="button" class="btn btn-ghost btn-sm" (click)="cargar()">Reintentar</button></p>
      } @else {
        <p class="estado">
          @switch (dato()?.origen) {
            @case ('docente') { <app-status-pill texto="Escrito por ti" tono="success" /> }
            @case ('ia') { <app-status-pill texto="Borrador generado con IA" tono="warning" /> <span class="nota">Revísalo y guárdalo para dejarlo como oficial.</span> }
            @default { <app-status-pill texto="Falta el paso a paso" tono="neutral" /> <span class="nota">Si no lo escribes, la IA lo redactará al crear el primer refuerzo.</span> }
          }
        </p>

        @if (!editando()) {
          @if (dato()?.pasos?.length) {
            <ol class="pasos">
              @for (p of dato()!.pasos; track $index) { <li><app-math-text [text]="p" /></li> }
            </ol>
          }
          <button type="button" class="btn btn-secondary" (click)="editar()">{{ dato()?.pasos?.length ? 'Editar paso a paso' : 'Escribir paso a paso' }}</button>
        } @else {
          <label class="campo" for="pasos-{{ idPregunta() }}">Un paso por línea (no hace falta numerarlos). Las fórmulas van entre signos $, por ejemplo $x^2-9$; el dinero se escribe con \\$ delante.</label>
          <textarea id="pasos-{{ idPregunta() }}" class="field" rows="7" [value]="borrador()" (input)="borrador.set($any($event.target).value)"></textarea>
          @if (vistaPrevia().length) {
            <p class="etiqueta">Así se verá:</p>
            <ol class="pasos">
              @for (p of vistaPrevia(); track $index) { <li><app-math-text [text]="p" /></li> }
            </ol>
          }
          @if (error()) { <p class="error" role="alert">{{ error() }}</p> }
          <div class="acciones">
            <button type="button" class="btn btn-primary" [disabled]="guardando() || !vistaPrevia().length" (click)="guardar()">{{ guardando() ? 'Guardando…' : 'Guardar paso a paso' }}</button>
            <button type="button" class="btn btn-ghost" [disabled]="guardando()" (click)="cancelar()">Cancelar</button>
          </div>
        }
      }
    </app-card>
  `,
  styles: `
    :host { display: block; }
    .estado { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); margin: 0 0 var(--space-s); }
    .nota, .etiqueta { color: var(--color-ink-muted); font-size: 0.875rem; }
    .etiqueta { margin: var(--space-s) 0 var(--space-3xs); font-weight: 600; }
    .pasos { display: grid; gap: var(--space-2xs); margin: 0 0 var(--space-s); padding-left: 1.5rem; }
    .campo { display: block; margin-bottom: var(--space-2xs); color: var(--color-ink-muted); font-size: 0.875rem; }
    textarea { width: 100%; font: inherit; resize: vertical; }
    .error { margin: var(--space-xs) 0 0; color: var(--color-danger-ink); font-weight: 500; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-xs); margin-top: var(--space-s); }
  `,
})
export class PasoAPasoComponent {
  readonly idSesion = input.required<number>();
  readonly idPregunta = input.required<number>();

  private readonly api = inject(AnaliticaService);
  protected readonly dato = signal<ExplicacionPregunta | null>(null);
  protected readonly cargando = signal(true);
  protected readonly errorCarga = signal(false);
  protected readonly editando = signal(false);
  protected readonly borrador = signal('');
  protected readonly guardando = signal(false);
  protected readonly error = signal('');
  /** Los pasos tal como quedarían: uno por línea, sin la numeración que alguien haya escrito a mano. */
  protected readonly vistaPrevia = computed(() => this.borrador().split('\n')
    .map(l => l.replace(/^\s*(?:\d+[.)]\s+|[-•*]\s+)/, '').trim()).filter(Boolean));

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
    this.api.getExplicacionPregunta(this.idSesion(), pregunta).subscribe({
      next: d => { if (pregunta === this.idPregunta()) { this.dato.set(d); this.cargando.set(false); } },
      error: () => { this.errorCarga.set(true); this.cargando.set(false); },
    });
  }

  protected editar(): void {
    this.borrador.set((this.dato()?.pasos ?? []).join('\n'));
    this.error.set('');
    this.editando.set(true);
  }

  protected cancelar(): void {
    this.editando.set(false);
    this.error.set('');
  }

  protected guardar(): void {
    this.guardando.set(true);
    this.error.set('');
    this.api.guardarExplicacionPregunta(this.idSesion(), this.idPregunta(), this.vistaPrevia()).subscribe({
      next: d => { this.dato.set(d); this.guardando.set(false); this.editando.set(false); },
      error: (e: HttpErrorResponse) => {
        this.error.set(typeof e.error?.detail === 'string' ? e.error.detail : 'No pudimos guardar el paso a paso. Inténtalo de nuevo.');
        this.guardando.set(false);
      },
    });
  }
}
