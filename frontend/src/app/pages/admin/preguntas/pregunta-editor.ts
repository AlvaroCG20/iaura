import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, Router } from '@angular/router';
import { OAAdmin, PreguntaDetalleAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { MathTextComponent } from '../../../shared/components/math-text/math-text';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

interface AlternativaForm { id_alternativa: number | null; texto: string; es_correcta: boolean; nota_error: string; autor: string | null }

/** Editor de una pregunta (nueva o existente) con vista previa de las fórmulas. */
@Component({
  selector: 'app-admin-pregunta-editor',
  imports: [FormsModule, PageHeaderComponent, SkeletonComponent, ErrorStateComponent, MathTextComponent, ConfirmDialogComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="id() ? 'Pregunta ' + id() : 'Nueva pregunta'" subtitulo="Escribe las fórmulas entre signos de peso, por ejemplo $\\dfrac{1}{2}$."
        [migajas]="[{ label: 'Preguntas', link: '/admin/preguntas' }]" />

      @if (cargando()) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else if (errorCarga()) {
        <app-error-state mensaje="No pudimos abrir la pregunta." (reintentar)="cargar()" />
      } @else {
        @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
        @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }
        @if (bloqueada()) {
          <p class="aviso" role="note">Esta pregunta ya tiene respuestas o plantillas de IA. Puedes corregir textos, notas, OA y explicación, pero no cambiar la alternativa correcta ni agregar o quitar alternativas. Para eso usa «Duplicar».</p>
        }

        <form class="editor" (submit)="guardar($event)" novalidate>
          <div class="col">
            <label>Enunciado<textarea class="field" rows="5" [(ngModel)]="enunciado" name="enunciado" required></textarea></label>

            <fieldset>
              <legend>Alternativas</legend>
              @for (a of alternativas; track $index; let i = $index) {
                <div class="alt">
                  <label class="correcta"><input type="radio" name="correcta" [checked]="a.es_correcta" [disabled]="bloqueada()" (change)="marcarCorrecta(i)" /> Correcta</label>
                  <input class="field" [(ngModel)]="a.texto" [name]="'alt' + i" [attr.aria-label]="'Alternativa ' + (i + 1)" />
                  @if (!a.es_correcta) {
                    <input class="field nota" [(ngModel)]="a.nota_error" [name]="'nota' + i" placeholder="Qué suele confundir quien elige esta (opcional)" [attr.aria-label]="'Nota de la alternativa ' + (i + 1)" />
                  }
                  <button type="button" class="btn btn-ghost btn-sm" [disabled]="bloqueada() || alternativas.length <= 2" (click)="quitar(i)">Quitar</button>
                </div>
              }
              <button type="button" class="btn btn-secondary btn-sm" [disabled]="bloqueada() || alternativas.length >= 6" (click)="agregar()">Agregar alternativa</button>
            </fieldset>

            <label>Paso a paso (lo ve el estudiante al revisar y sirve para el refuerzo)
              <textarea class="field" rows="5" [(ngModel)]="explicacion" name="explicacion"></textarea>
            </label>
          </div>

          <div class="col">
            <fieldset>
              <legend>Objetivos de aprendizaje</legend>
              <div class="oas">
                @for (o of oas(); track o.id_oa) {
                  <label class="oa"><input type="checkbox" [checked]="seleccionados.includes(o.id_oa)" (change)="alternarOA(o.id_oa)" /> {{ o.codigo }} · {{ o.nivel }} <span class="eje">{{ o.eje }}</span></label>
                }
              </div>
            </fieldset>
            <label>Dificultad
              <select class="field" [(ngModel)]="dificultad" name="dificultad"><option [ngValue]="null">Sin indicar</option><option>Baja</option><option>Media</option><option>Alta</option></select>
            </label>
            <label class="inline"><input type="checkbox" [(ngModel)]="activa" name="activa" /> Pregunta activa (se puede usar en actividades)</label>

            <section class="vista" aria-label="Vista previa">
              <h2>Vista previa</h2>
              <div class="previa"><app-math-text [text]="enunciado" /></div>
              <ol class="previa-alts">
                @for (a of alternativas; track $index) {
                  <li [class.ok]="a.es_correcta"><app-math-text [text]="a.texto" />@if (a.es_correcta) { <span class="sr-only"> (correcta)</span> }</li>
                }
              </ol>
            </section>
          </div>

          <div class="acciones">
            <button type="submit" class="btn btn-primary" [disabled]="ocupado()">{{ id() ? 'Guardar cambios' : 'Crear pregunta' }}</button>
            @if (id()) {
              <button type="button" class="btn btn-secondary" (click)="duplicar()" [disabled]="ocupado()">Duplicar</button>
              <button type="button" class="btn btn-danger" (click)="borrando.set(true)" [disabled]="ocupado() || !puedeBorrar()">Borrar</button>
              @if (!puedeBorrar()) { <span class="ayuda">No se puede borrar porque está en uso; desactívala si ya no la quieres.</span> }
            }
          </div>
        </form>
      }
    </div>

    <app-confirm-dialog [open]="borrando()" title="¿Borrar esta pregunta?" description="Se elimina para siempre junto con sus alternativas. Solo es posible porque nadie la ha usado."
      confirmLabel="Borrar" cancelLabel="Cancelar" variant="danger" (confirm)="borrar()" (cancel)="borrando.set(false)" />
  `,
  styles: `
    .editor { display: grid; grid-template-columns: repeat(auto-fit, minmax(20rem, 1fr)); gap: var(--space-m); align-items: start; }
    .col { display: grid; gap: var(--space-s); }
    .acciones { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: var(--space-2xs); align-items: center; }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    label.inline { display: flex; align-items: center; gap: var(--space-2xs); }
    fieldset { display: grid; gap: var(--space-xs); margin: 0; padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); }
    legend { padding: 0 var(--space-3xs); font-weight: 600; }
    .alt { display: grid; grid-template-columns: auto 1fr auto; gap: var(--space-2xs); align-items: center; }
    .alt .nota { grid-column: 2 / 3; font-size: 0.8125rem; }
    .correcta { display: flex; align-items: center; gap: var(--space-3xs); white-space: nowrap; }
    .oas { display: grid; gap: var(--space-3xs); max-height: 16rem; overflow: auto; }
    .oa { display: flex; align-items: baseline; gap: var(--space-2xs); font-weight: 400; }
    .eje { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .vista { padding: var(--space-s); border: 1px dashed var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .vista h2 { margin: 0 0 var(--space-xs); font-size: var(--step-0); }
    .previa-alts { margin: var(--space-xs) 0 0; padding-left: var(--space-m); list-style: upper-alpha; display: grid; gap: var(--space-3xs); }
    .previa-alts li.ok { font-weight: 600; }
    .aviso { margin: 0 0 var(--space-s); padding: var(--space-xs) var(--space-s); border-radius: var(--radius-card); background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .mensaje { margin: 0 0 var(--space-xs); color: var(--color-success-ink); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    .ayuda { color: var(--color-ink-muted); font-size: var(--step--1); }
  `,
})
export class AdminPreguntaEditorComponent {
  private readonly api = inject(AdminService);
  private readonly router = inject(Router);
  private readonly ruta = inject(ActivatedRoute);

  protected readonly id = signal<number | null>(null);
  protected readonly oas = signal<OAAdmin[]>([]);
  protected readonly cargando = signal(true);
  protected readonly errorCarga = signal(false);
  protected readonly ocupado = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly bloqueada = signal(false);
  protected readonly puedeBorrar = signal(true);
  protected readonly borrando = signal(false);

  protected enunciado = '';
  protected explicacion = '';
  protected dificultad: string | null = null;
  protected activa = true;
  protected seleccionados: number[] = [];
  protected alternativas: AlternativaForm[] = [];

  constructor() {
    this.api.oas().subscribe({ next: o => this.oas.set(o), error: () => undefined });
    this.cargar();
  }

  protected cargar(): void {
    const raw = this.ruta.snapshot.paramMap.get('id');
    this.errorCarga.set(false);
    if (!raw) {
      this.id.set(null);
      this.alternativas = [this.vacia(true), this.vacia(false), this.vacia(false), this.vacia(false)];
      this.cargando.set(false);
      return;
    }
    this.id.set(Number(raw));
    this.cargando.set(true);
    this.api.pregunta(Number(raw)).subscribe({
      next: p => { this.aplicar(p); this.cargando.set(false); },
      error: () => { this.errorCarga.set(true); this.cargando.set(false); },
    });
  }

  private vacia(correcta: boolean): AlternativaForm {
    return { id_alternativa: null, texto: '', es_correcta: correcta, nota_error: '', autor: null };
  }

  private aplicar(p: PreguntaDetalleAdmin): void {
    this.id.set(p.id_pregunta);
    this.enunciado = p.enunciado;
    this.explicacion = p.explicacion ?? '';
    this.dificultad = p.dificultad;
    this.activa = p.activa;
    this.seleccionados = [...p.ids_oa];
    this.alternativas = p.alternativas.map(a => ({ id_alternativa: a.id_alternativa, texto: a.texto, es_correcta: a.es_correcta, nota_error: a.nota_error ?? '', autor: a.nota_error_autor }));
    this.bloqueada.set(p.uso.estructura_bloqueada);
    this.puedeBorrar.set(p.uso.se_puede_borrar);
  }

  protected marcarCorrecta(i: number): void {
    this.alternativas = this.alternativas.map((a, j) => ({ ...a, es_correcta: i === j, nota_error: i === j ? '' : a.nota_error }));
  }

  protected agregar(): void { this.alternativas = [...this.alternativas, this.vacia(false)]; }

  protected quitar(i: number): void {
    const quitada = this.alternativas[i];
    this.alternativas = this.alternativas.filter((_, j) => j !== i);
    if (quitada.es_correcta && this.alternativas.length) this.alternativas[0] = { ...this.alternativas[0], es_correcta: true };
  }

  protected alternarOA(id: number): void {
    this.seleccionados = this.seleccionados.includes(id) ? this.seleccionados.filter(c => c !== id) : [...this.seleccionados, id];
  }

  private motivo(err: unknown, porDefecto: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : porDefecto;
  }

  protected guardar(ev: Event): void {
    ev.preventDefault();
    this.falla.set('');
    this.mensaje.set('');
    const datos = {
      enunciado: this.enunciado, dificultad: this.dificultad, activa: this.activa, ids_oa: this.seleccionados,
      explicacion: this.explicacion.trim() || null,
      alternativas: this.alternativas.map(a => ({ id_alternativa: a.id_alternativa, texto: a.texto, es_correcta: a.es_correcta, nota_error: a.nota_error.trim() || null })),
    };
    const id = this.id();
    this.ocupado.set(true);
    const llamada = id ? this.api.guardarPregunta(id, datos) : this.api.crearPregunta(datos);
    llamada.subscribe({
      next: p => {
        this.ocupado.set(false);
        if (!id) { void this.router.navigate(['/admin/preguntas', p.id_pregunta]); return; }
        this.aplicar(p);
        this.mensaje.set('Cambios guardados.');
      },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo guardar la pregunta.')); },
    });
  }

  protected duplicar(): void {
    const id = this.id();
    if (!id) return;
    this.ocupado.set(true);
    this.api.duplicarPregunta(id).subscribe({
      next: p => { this.ocupado.set(false); void this.router.navigate(['/admin/preguntas', p.id_pregunta]).then(() => this.cargar()); },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo duplicar.')); },
    });
  }

  protected borrar(): void {
    const id = this.id();
    this.borrando.set(false);
    if (!id) return;
    this.api.eliminarPregunta(id).subscribe({
      next: () => void this.router.navigate(['/admin/preguntas']),
      error: err => this.falla.set(this.motivo(err, 'No se pudo borrar la pregunta.')),
    });
  }
}
