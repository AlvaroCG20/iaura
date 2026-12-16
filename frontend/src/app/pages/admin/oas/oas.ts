import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { EjeAdmin, OAAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

/** Objetivos de aprendizaje y ejes temáticos: ver, corregir los nombres sencillos, crear y borrar los que no se usan. */
@Component({
  selector: 'app-admin-oas',
  imports: [FormsModule, PageHeaderComponent, SkeletonComponent, ErrorStateComponent, ConfirmDialogComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Objetivos y ejes" subtitulo="Los OA oficiales y sus ejes. El nombre sencillo es lo que ve el estudiante." />
      @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar los objetivos." (reintentar)="cargar()" />
      } @else if (oas() === null) {
        <app-skeleton variante="row" [cantidad]="6" />
      } @else {
        <h2>Ejes</h2>
        <div class="tabla-marco">
          <table class="tabla">
            <caption class="sr-only">Ejes temáticos</caption>
            <thead><tr><th scope="col">Eje</th><th scope="col">OA</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (e of ejes(); track e.id_eje) {
                <tr>
                  <th scope="row" class="nombre">
                    @if (editEje === e.id_eje) { <input class="field" [(ngModel)]="nombreEje" name="ne" aria-label="Nombre del eje" (keydown.enter)="guardarEje(e)" /> } @else { {{ e.nombre }} }
                  </th>
                  <td class="num">{{ e.n_oa }}</td>
                  <td class="acciones-fila">
                    @if (editEje === e.id_eje) {
                      <button type="button" class="btn btn-primary btn-sm" (click)="guardarEje(e)">Guardar</button>
                      <button type="button" class="btn btn-ghost btn-sm" (click)="editEje = null">Cancelar</button>
                    } @else {
                      <button type="button" class="btn btn-ghost btn-sm" (click)="editEje = e.id_eje; nombreEje = e.nombre">Renombrar</button>
                      <button type="button" class="btn btn-ghost btn-sm" (click)="pedirBorrarEje(e)">Borrar</button>
                    }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
        <form class="fila" (submit)="crearEje($event)">
          <input class="field" [(ngModel)]="ejeNuevo" name="ejenuevo" placeholder="Nombre del eje nuevo" aria-label="Nombre del eje nuevo" />
          <button type="submit" class="btn btn-secondary btn-sm" [disabled]="!ejeNuevo.trim()">Agregar eje</button>
        </form>

        <h2>Objetivos de aprendizaje</h2>
        <div class="tabla-marco">
          <table class="tabla">
            <caption class="sr-only">Objetivos de aprendizaje</caption>
            <thead><tr><th scope="col">Código</th><th scope="col">Nivel</th><th scope="col">Eje</th><th scope="col">Preguntas</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (o of oas(); track o.id_oa) {
                <tr>
                  <th scope="row" class="nombre">{{ o.codigo }}</th>
                  <td>{{ o.nivel }}</td>
                  <td>{{ o.eje }}</td>
                  <td class="num">{{ o.n_preguntas }}</td>
                  <td class="acciones-fila"><button type="button" class="btn btn-ghost btn-sm" (click)="abrir(o)">{{ editando?.id_oa === o.id_oa ? 'Cerrar' : 'Editar' }}</button></td>
                </tr>
              }
            </tbody>
          </table>
        </div>

        @if (editando; as o) {
          <form class="panel" (submit)="guardarOA($event)" novalidate>
            <h2>{{ o.codigo }} · {{ o.nivel }}</h2>
            <label>Redacción oficial<textarea class="field" rows="4" [(ngModel)]="form.descripcion" name="desc"></textarea></label>
            <label>Nombre sencillo (lo ve el estudiante, máx. 80)<input class="field" maxlength="80" [(ngModel)]="form.nombre_sencillo" name="ns" /></label>
            <label>Explicación sencilla (máx. 300)<textarea class="field" rows="3" maxlength="300" [(ngModel)]="form.explicacion_sencilla" name="es"></textarea></label>
            <div class="acciones">
              <button class="btn btn-primary" type="submit">Guardar</button>
              <button class="btn btn-danger" type="button" [disabled]="o.n_preguntas > 0" (click)="confirmarBorrarOA.set(true)">Borrar OA</button>
              @if (o.n_preguntas > 0) { <span class="ayuda">Tiene preguntas asociadas: no se puede borrar.</span> }
            </div>
          </form>
        }

        <form class="panel" (submit)="crearOA($event)" novalidate>
          <h2>Agregar un OA</h2>
          <div class="campos">
            <label>Código<input class="field" [(ngModel)]="nuevo.codigo" name="c" placeholder="OA 1" /></label>
            <label>Nivel<input class="field" [(ngModel)]="nuevo.nivel" name="n" placeholder="1º Medio" /></label>
            <label>Eje<select class="field" [(ngModel)]="nuevo.id_eje" name="e"><option [ngValue]="null">Elegir…</option>@for (e of ejes(); track e.id_eje) { <option [ngValue]="e.id_eje">{{ e.nombre }}</option> }</select></label>
          </div>
          <label>Redacción<textarea class="field" rows="3" [(ngModel)]="nuevo.descripcion" name="d"></textarea></label>
          <div class="acciones"><button class="btn btn-secondary" type="submit" [disabled]="!nuevo.codigo.trim() || !nuevo.descripcion.trim() || nuevo.id_eje === null">Agregar OA</button></div>
        </form>
      }
    </div>

    <app-confirm-dialog [open]="confirmarBorrarOA()" title="¿Borrar este OA?" description="Solo se puede porque no tiene preguntas ni resultados."
      confirmLabel="Borrar" cancelLabel="Cancelar" variant="danger" (confirm)="borrarOA()" (cancel)="confirmarBorrarOA.set(false)" />
    <app-confirm-dialog [open]="ejePorBorrar() !== null" title="¿Borrar este eje?" description="Solo se puede si no tiene OA, preguntas ni resultados."
      confirmLabel="Borrar" cancelLabel="Cancelar" variant="danger" (confirm)="borrarEje()" (cancel)="ejePorBorrar.set(null)" />
  `,
  styles: `
    h2 { margin: var(--space-m) 0 var(--space-xs); font-size: var(--step-1); }
    .panel { display: grid; gap: var(--space-s); margin: var(--space-m) 0; padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .panel h2 { margin: 0; }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: var(--space-s); }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    .acciones, .acciones-fila, .fila { display: flex; flex-wrap: wrap; gap: var(--space-2xs); align-items: center; }
    .fila { margin-top: var(--space-xs); }
    .ayuda { color: var(--color-ink-muted); font-size: var(--step--1); }
    .mensaje { margin: 0 0 var(--space-xs); color: var(--color-success-ink); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
  `,
})
export class AdminOasComponent {
  private readonly api = inject(AdminService);

  protected readonly oas = signal<OAAdmin[] | null>(null);
  protected readonly ejes = signal<EjeAdmin[]>([]);
  protected readonly error = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly confirmarBorrarOA = signal(false);
  protected readonly ejePorBorrar = signal<EjeAdmin | null>(null);

  protected editando: OAAdmin | null = null;
  protected form = { descripcion: '', nombre_sencillo: '', explicacion_sencilla: '' };
  protected editEje: number | null = null;
  protected nombreEje = '';
  protected ejeNuevo = '';
  protected nuevo = { codigo: '', nivel: '', id_eje: null as number | null, descripcion: '' };

  constructor() { this.cargar(); }

  protected cargar(): void {
    this.error.set(false);
    this.api.oas().subscribe({ next: o => this.oas.set(o), error: () => this.error.set(true) });
    this.api.ejes().subscribe({ next: e => this.ejes.set(e), error: () => this.error.set(true) });
  }

  private motivo(err: unknown, porDefecto: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : porDefecto;
  }

  private ok(texto: string): void { this.mensaje.set(texto); this.falla.set(''); }
  private mal(err: unknown, por: string): void { this.mensaje.set(''); this.falla.set(this.motivo(err, por)); }

  protected abrir(o: OAAdmin): void {
    if (this.editando?.id_oa === o.id_oa) { this.editando = null; return; }
    this.editando = o;
    this.form = { descripcion: o.descripcion, nombre_sencillo: o.nombre_sencillo ?? '', explicacion_sencilla: o.explicacion_sencilla ?? '' };
  }

  protected guardarOA(ev: Event): void {
    ev.preventDefault();
    const o = this.editando;
    if (!o) return;
    this.api.actualizarOA(o.id_oa, { descripcion: this.form.descripcion, nombre_sencillo: this.form.nombre_sencillo, explicacion_sencilla: this.form.explicacion_sencilla }).subscribe({
      next: lista => { this.oas.set(lista); this.editando = lista.find(x => x.id_oa === o.id_oa) ?? null; this.ok('OA actualizado.'); },
      error: err => this.mal(err, 'No se pudo guardar el OA.'),
    });
  }

  protected borrarOA(): void {
    const o = this.editando;
    this.confirmarBorrarOA.set(false);
    if (!o) return;
    this.api.eliminarOA(o.id_oa).subscribe({
      next: lista => { this.oas.set(lista); this.editando = null; this.cargar(); this.ok('OA borrado.'); },
      error: err => this.mal(err, 'No se pudo borrar el OA.'),
    });
  }

  protected crearOA(ev: Event): void {
    ev.preventDefault();
    if (this.nuevo.id_eje === null) return;
    this.api.crearOA({ codigo: this.nuevo.codigo.trim(), descripcion: this.nuevo.descripcion.trim(), id_eje: this.nuevo.id_eje, nivel: this.nuevo.nivel.trim() || null }).subscribe({
      next: lista => { this.oas.set(lista); this.nuevo = { codigo: '', nivel: '', id_eje: null, descripcion: '' }; this.cargar(); this.ok('OA agregado.'); },
      error: err => this.mal(err, 'No se pudo agregar el OA.'),
    });
  }

  protected crearEje(ev: Event): void {
    ev.preventDefault();
    this.api.crearEje(this.ejeNuevo.trim()).subscribe({
      next: l => { this.ejes.set(l); this.ejeNuevo = ''; this.ok('Eje agregado.'); },
      error: err => this.mal(err, 'No se pudo agregar el eje.'),
    });
  }

  protected guardarEje(e: EjeAdmin): void {
    this.api.actualizarEje(e.id_eje, this.nombreEje).subscribe({
      next: l => { this.ejes.set(l); this.editEje = null; this.cargar(); this.ok('Eje renombrado.'); },
      error: err => this.mal(err, 'No se pudo renombrar el eje.'),
    });
  }

  protected pedirBorrarEje(e: EjeAdmin): void { this.ejePorBorrar.set(e); }

  protected borrarEje(): void {
    const e = this.ejePorBorrar();
    this.ejePorBorrar.set(null);
    if (!e) return;
    this.api.eliminarEje(e.id_eje).subscribe({
      next: l => { this.ejes.set(l); this.ok('Eje borrado.'); },
      error: err => this.mal(err, 'No se pudo borrar el eje.'),
    });
  }
}
