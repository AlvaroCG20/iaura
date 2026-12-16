import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ActividadDetalleAdmin, PreguntaFilaAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { MathTextComponent } from '../../../shared/components/math-text/math-text';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

interface Elegida { id_pregunta: number; enunciado: string }

/** Editor de una actividad: datos básicos y preguntas ordenables. */
@Component({
  selector: 'app-admin-actividad-editor',
  imports: [FormsModule, RouterLink, PageHeaderComponent, SkeletonComponent, ErrorStateComponent, MathTextComponent, ConfirmDialogComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="id() ? 'Actividad ' + id() : 'Nueva actividad'" [migajas]="[{ label: 'Actividades', link: '/admin/actividades' }]" />

      @if (cargando()) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else if (errorCarga()) {
        <app-error-state mensaje="No pudimos abrir la actividad." (reintentar)="cargar()" />
      } @else {
        @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
        @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }
        @if (bloqueada()) {
          <p class="aviso" role="note">Esta actividad ya tiene partidas: puedes cambiar su nombre y descripción, pero no sus preguntas. Para otra versión usa «Duplicar».</p>
        }

        <form class="editor" (submit)="guardar($event)" novalidate>
          <div class="col">
            <label>Nombre<input class="field" [(ngModel)]="nombre" name="nombre" required /></label>
            <label>Descripción (opcional)<textarea class="field" rows="2" [(ngModel)]="descripcion" name="descripcion"></textarea></label>
            <div class="dos">
              <label>Tiempo límite (minutos, opcional)<input class="field" type="number" min="1" [(ngModel)]="tiempo" name="tiempo" /></label>
              <label>Intentos máximos por pregunta (opcional)<input class="field" type="number" min="1" [(ngModel)]="intentos" name="intentos" /></label>
            </div>

            <fieldset>
              <legend>Preguntas de la actividad ({{ elegidas().length }})</legend>
              @for (p of elegidas(); track p.id_pregunta; let i = $index) {
                <div class="fila-preg">
                  <span class="num">{{ i + 1 }}.</span>
                  <div class="texto"><app-math-text [text]="resumen(p.enunciado)" /></div>
                  <div class="mover">
                    <button type="button" class="btn btn-ghost btn-sm" [disabled]="bloqueada() || i === 0" (click)="mover(i, -1)" [attr.aria-label]="'Subir pregunta ' + (i + 1)">Subir</button>
                    <button type="button" class="btn btn-ghost btn-sm" [disabled]="bloqueada() || i === elegidas().length - 1" (click)="mover(i, 1)" [attr.aria-label]="'Bajar pregunta ' + (i + 1)">Bajar</button>
                    <button type="button" class="btn btn-ghost btn-sm" [disabled]="bloqueada()" (click)="quitar(i)" [attr.aria-label]="'Quitar pregunta ' + (i + 1)">Quitar</button>
                  </div>
                </div>
              } @empty { <p class="ayuda">Todavía no hay preguntas. Agrégalas desde la lista de la derecha.</p> }
            </fieldset>
          </div>

          <div class="col">
            <fieldset>
              <legend>Agregar preguntas</legend>
              <label>Buscar<input class="field" type="search" [ngModel]="busqueda()" (ngModelChange)="busqueda.set($event)" name="busqueda" placeholder="Texto del enunciado" /></label>
              <div class="disponibles">
                @for (p of disponibles(); track p.id_pregunta) {
                  <div class="fila-preg">
                    <span class="num">{{ p.id_pregunta }}</span>
                    <div class="texto"><app-math-text [text]="resumen(p.enunciado)" /></div>
                    <button type="button" class="btn btn-secondary btn-sm" [disabled]="bloqueada()" (click)="agregar(p)">Agregar</button>
                  </div>
                } @empty { <p class="ayuda">No hay preguntas que coincidan.</p> }
              </div>
            </fieldset>
          </div>

          <div class="acciones">
            <button type="submit" class="btn btn-primary" [disabled]="ocupado()">{{ id() ? 'Guardar cambios' : 'Crear actividad' }}</button>
            @if (id()) {
              <a class="btn btn-secondary" [routerLink]="['/admin/salas']" [queryParams]="{ actividad: id() }">Crear una sala</a>
              <button type="button" class="btn btn-secondary" (click)="duplicar()" [disabled]="ocupado()">Duplicar</button>
              <button type="button" class="btn btn-danger" (click)="borrando.set(true)" [disabled]="ocupado() || !puedeBorrar()">Borrar</button>
              @if (!puedeBorrar()) { <span class="ayuda">Tiene salas; no se puede borrar.</span> }
            }
          </div>
        </form>
      }
    </div>

    <app-confirm-dialog [open]="borrando()" title="¿Borrar esta actividad?" description="Se elimina para siempre (las preguntas no se borran). Solo es posible porque no tiene salas."
      confirmLabel="Borrar" cancelLabel="Cancelar" variant="danger" (confirm)="borrar()" (cancel)="borrando.set(false)" />
  `,
  styles: `
    .editor { display: grid; grid-template-columns: repeat(auto-fit, minmax(22rem, 1fr)); gap: var(--space-m); align-items: start; }
    .col { display: grid; gap: var(--space-s); }
    .dos { display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: var(--space-s); }
    .acciones { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: var(--space-2xs); align-items: center; }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    fieldset { display: grid; gap: var(--space-xs); margin: 0; padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); }
    legend { padding: 0 var(--space-3xs); font-weight: 600; }
    .fila-preg { display: grid; grid-template-columns: 2rem 1fr auto; gap: var(--space-2xs); align-items: center; padding: var(--space-3xs) 0; border-bottom: 1px solid var(--color-border); }
    .texto { min-width: 0; font-size: 0.875rem; }
    .mover { display: flex; gap: var(--space-3xs); }
    .disponibles { display: grid; max-height: 28rem; overflow: auto; }
    .aviso { margin: 0 0 var(--space-s); padding: var(--space-xs) var(--space-s); border-radius: var(--radius-card); background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .mensaje { margin: 0 0 var(--space-xs); color: var(--color-success-ink); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    .ayuda { margin: 0; color: var(--color-ink-muted); font-size: var(--step--1); }
  `,
})
export class AdminActividadEditorComponent {
  private readonly api = inject(AdminService);
  private readonly router = inject(Router);
  private readonly ruta = inject(ActivatedRoute);

  protected readonly id = signal<number | null>(null);
  protected readonly cargando = signal(true);
  protected readonly errorCarga = signal(false);
  protected readonly ocupado = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly bloqueada = signal(false);
  protected readonly puedeBorrar = signal(true);
  protected readonly borrando = signal(false);
  protected readonly elegidas = signal<Elegida[]>([]);
  protected readonly todas = signal<PreguntaFilaAdmin[]>([]);
  protected readonly busqueda = signal('');
  protected readonly disponibles = computed(() => {
    const usadas = new Set(this.elegidas().map(p => p.id_pregunta));
    const q = this.busqueda().trim().toLowerCase();
    return this.todas().filter(p => p.activa && !usadas.has(p.id_pregunta) && (!q || p.enunciado.toLowerCase().includes(q)));
  });

  protected nombre = '';
  protected descripcion = '';
  protected tiempo: number | null = null;
  protected intentos: number | null = null;

  constructor() {
    this.api.preguntas().subscribe({ next: p => this.todas.set(p), error: () => undefined });
    this.cargar();
  }

  protected cargar(): void {
    const raw = this.ruta.snapshot.paramMap.get('id');
    this.errorCarga.set(false);
    if (!raw) { this.id.set(null); this.cargando.set(false); return; }
    this.cargando.set(true);
    this.api.actividad(Number(raw)).subscribe({
      next: a => { this.aplicar(a); this.cargando.set(false); },
      error: () => { this.errorCarga.set(true); this.cargando.set(false); },
    });
  }

  private aplicar(a: ActividadDetalleAdmin): void {
    this.id.set(a.id_actividad);
    this.nombre = a.nombre;
    this.descripcion = a.descripcion ?? '';
    this.tiempo = a.tiempo_limite;
    this.intentos = a.max_intentos;
    this.elegidas.set(a.preguntas.map(p => ({ id_pregunta: p.id_pregunta, enunciado: p.enunciado })));
    this.bloqueada.set(a.preguntas_bloqueadas);
    this.puedeBorrar.set(a.se_puede_borrar);
  }

  protected resumen(t: string): string { return t.length > 140 ? t.slice(0, 140).replace(/\$[^$]*$/, '') + '…' : t; }

  protected agregar(p: PreguntaFilaAdmin): void { this.elegidas.update(l => [...l, { id_pregunta: p.id_pregunta, enunciado: p.enunciado }]); }
  protected quitar(i: number): void { this.elegidas.update(l => l.filter((_, j) => j !== i)); }
  protected mover(i: number, d: number): void {
    this.elegidas.update(l => { const c = [...l]; [c[i], c[i + d]] = [c[i + d], c[i]]; return c; });
  }

  private motivo(err: unknown, por: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : por;
  }

  protected guardar(ev: Event): void {
    ev.preventDefault();
    this.falla.set('');
    this.mensaje.set('');
    const datos = { nombre: this.nombre, descripcion: this.descripcion.trim() || null, tiempo_limite: this.tiempo || null,
      max_intentos: this.intentos || null, ids_preguntas: this.elegidas().map(p => p.id_pregunta) };
    const id = this.id();
    this.ocupado.set(true);
    (id ? this.api.guardarActividad(id, datos) : this.api.crearActividad(datos)).subscribe({
      next: a => {
        this.ocupado.set(false);
        if (!id) { void this.router.navigate(['/admin/actividades', a.id_actividad]); return; }
        this.aplicar(a);
        this.mensaje.set('Cambios guardados.');
      },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo guardar la actividad.')); },
    });
  }

  protected duplicar(): void {
    const id = this.id();
    if (!id) return;
    this.api.duplicarActividad(id).subscribe({
      next: a => void this.router.navigate(['/admin/actividades', a.id_actividad]).then(() => this.cargar()),
      error: err => this.falla.set(this.motivo(err, 'No se pudo duplicar.')),
    });
  }

  protected borrar(): void {
    const id = this.id();
    this.borrando.set(false);
    if (!id) return;
    this.api.eliminarActividad(id).subscribe({
      next: () => void this.router.navigate(['/admin/actividades']),
      error: err => this.falla.set(this.motivo(err, 'No se pudo borrar la actividad.')),
    });
  }
}
