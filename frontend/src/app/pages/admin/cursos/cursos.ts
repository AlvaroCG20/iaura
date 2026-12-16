import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { CursoAdmin, CursoDetalle, UsuarioAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

/** Cursos del año: crear, ver estudiantes, matricular por número y asignar docentes. */
@Component({
  selector: 'app-admin-cursos',
  imports: [FormsModule, PageHeaderComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent, ConfirmDialogComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Cursos" subtitulo="Crea cursos, matricula estudiantes y asigna docentes.">
        <button acciones type="button" class="btn btn-primary" (click)="creando.set(!creando())">Nuevo curso</button>
      </app-page-header>

      @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }

      @if (creando()) {
        <form class="panel" (submit)="crear($event)" novalidate>
          <h2>Nuevo curso</h2>
          <div class="campos">
            <label>Nombre<input class="field" [(ngModel)]="nuevo.nombre" name="nombre" placeholder="1º Medio A" required /></label>
            <label>Año<input class="field" type="number" [(ngModel)]="nuevo.anio" name="anio" required /></label>
            <label>Colegio (opcional)<input class="field" [(ngModel)]="nuevo.institucion" name="institucion" /></label>
            <label>Ciudad (opcional)<input class="field" [(ngModel)]="nuevo.ciudad" name="ciudad" /></label>
          </div>
          <div class="acciones"><button class="btn btn-primary" type="submit">Crear curso</button><button class="btn btn-ghost" type="button" (click)="creando.set(false)">Cancelar</button></div>
        </form>
      }

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar los cursos." (reintentar)="cargar()" />
      } @else if (cursos() === null) {
        <app-skeleton variante="row" [cantidad]="4" />
      } @else if (!cursos()!.length) {
        <app-empty-state titulo="Aún no hay cursos" descripcion="Crea el primero con «Nuevo curso»." icono="book-open" />
      } @else {
        <div class="tabla-marco">
          <table class="tabla">
            <caption class="sr-only">Cursos</caption>
            <thead><tr><th scope="col">Curso</th><th scope="col">Año</th><th scope="col">Estudiantes</th><th scope="col">Docentes</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (c of cursos(); track c.id_curso_anio) {
                <tr>
                  <th scope="row" class="nombre">{{ c.nombre }}</th>
                  <td>{{ c.anio }}</td>
                  <td class="num">{{ c.n_estudiantes }}</td>
                  <td>{{ nombresDocentes(c) }}</td>
                  <td><button type="button" class="btn btn-ghost btn-sm" (click)="abrir(c.id_curso_anio)">{{ detalle()?.id_curso_anio === c.id_curso_anio ? 'Cerrar' : 'Administrar' }}</button></td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      }

      @if (detalle(); as d) {
        <section class="panel" aria-labelledby="det">
          <h2 id="det">{{ d.nombre }} {{ d.anio }}</h2>

          <h3>Docentes</h3>
          <ul class="lista">
            @for (doc of d.docentes; track doc.id_usuario) {
              <li>{{ doc.nombre_usuario }} <button type="button" class="btn btn-ghost btn-sm" (click)="quitarDocente(doc.id_usuario, doc.nombre_usuario)">Quitar</button></li>
            } @empty { <li class="ayuda">Sin docentes asignados.</li> }
          </ul>
          <div class="fila">
            <select class="field" [(ngModel)]="docenteElegido" name="docente" aria-label="Docente a asignar">
              <option [ngValue]="null">Elegir docente…</option>
              @for (u of docentes(); track u.id_usuario) { <option [ngValue]="u.id_usuario">{{ u.nombre_usuario }} ({{ u.numero_estudiante }})</option> }
            </select>
            <button type="button" class="btn btn-secondary btn-sm" [disabled]="docenteElegido === null" (click)="asignarDocente()">Asignar</button>
          </div>

          <h3>Matricular estudiantes</h3>
          <p class="ayuda">Escribe los números de estudiante separados por coma, espacio o salto de línea. Deben existir antes (créalos en «Usuarios»).</p>
          <textarea class="field" rows="3" [(ngModel)]="numeros" name="numeros" aria-label="Números de estudiante"></textarea>
          <div class="acciones"><button type="button" class="btn btn-primary btn-sm" [disabled]="!numeros.trim()" (click)="matricular()">Matricular</button></div>
          @if (sinEncontrar().length) { <p class="aviso-error">No existen: {{ sinEncontrar().join(', ') }}</p> }

          <h3>Estudiantes ({{ d.estudiantes.length }})</h3>
          @if (d.estudiantes.length) {
            <div class="tabla-marco">
              <table class="tabla">
                <caption class="sr-only">Estudiantes del curso</caption>
                <thead><tr><th scope="col">Nombre</th><th scope="col">N.º</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
                <tbody>
                  @for (e of d.estudiantes; track e.id_usuario) {
                    <tr>
                      <th scope="row" class="nombre">{{ e.nombre_usuario }}{{ e.activo ? '' : ' (desactivada)' }}</th>
                      <td class="num">{{ e.numero_estudiante }}</td>
                      <td><button type="button" class="btn btn-ghost btn-sm" (click)="pedirSacar(e.id_usuario, e.nombre_usuario)">Sacar del curso</button></td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          } @else { <p class="ayuda">Todavía no hay estudiantes matriculados.</p> }
        </section>
      }
    </div>

    <app-confirm-dialog [open]="confirmacion() !== null" [title]="confirmacion()?.titulo ?? ''" [description]="confirmacion()?.texto ?? ''"
      [confirmLabel]="confirmacion()?.boton ?? 'Confirmar'" cancelLabel="Cancelar" variant="danger"
      (confirm)="confirmar()" (cancel)="confirmacion.set(null)" />
  `,
  styles: `
    .panel { display: grid; gap: var(--space-s); margin: var(--space-m) 0; padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .panel h2 { margin: 0; font-size: var(--step-1); }
    .panel h3 { margin: var(--space-xs) 0 0; font-size: var(--step-0); }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-s); }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    .acciones, .fila { display: flex; flex-wrap: wrap; gap: var(--space-2xs); align-items: center; }
    .lista { margin: 0; padding-left: var(--space-m); display: grid; gap: var(--space-3xs); }
    .ayuda { margin: 0; color: var(--color-ink-muted); }
    .mensaje { margin: 0 0 var(--space-xs); color: var(--color-success-ink); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
  `,
})
export class AdminCursosComponent {
  private readonly api = inject(AdminService);

  protected readonly cursos = signal<CursoAdmin[] | null>(null);
  protected readonly detalle = signal<CursoDetalle | null>(null);
  protected readonly docentes = signal<UsuarioAdmin[]>([]);
  protected readonly error = signal(false);
  protected readonly creando = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly sinEncontrar = signal<string[]>([]);
  protected readonly confirmacion = signal<{ titulo: string; texto: string; boton: string; accion: () => void } | null>(null);

  protected nuevo = { nombre: '', anio: new Date().getFullYear(), institucion: '', ciudad: '' };
  protected numeros = '';
  protected docenteElegido: number | null = null;

  constructor() {
    this.cargar();
    this.api.usuarios({ rol: 'Docente', activo: true }).subscribe({ next: d => this.docentes.set(d), error: () => undefined });
  }

  protected cargar(): void {
    this.error.set(false);
    this.api.cursos().subscribe({ next: c => this.cursos.set(c), error: () => this.error.set(true) });
  }

  protected nombresDocentes(c: CursoAdmin): string {
    return c.docentes.map(d => d.nombre_usuario).join(', ') || '—';
  }

  private motivo(err: unknown, porDefecto: string): string {
    const detalle = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof detalle === 'string' ? detalle : porDefecto;
  }

  private avisar(ok: string): void { this.mensaje.set(ok); this.falla.set(''); }
  private fallar(err: unknown, porDefecto: string): void { this.mensaje.set(''); this.falla.set(this.motivo(err, porDefecto)); }

  protected crear(ev: Event): void {
    ev.preventDefault();
    this.api.crearCurso({
      nombre: this.nuevo.nombre.trim(), anio: Number(this.nuevo.anio),
      institucion: this.nuevo.institucion.trim() || null, ciudad: this.nuevo.ciudad.trim() || null,
    }).subscribe({
      next: d => { this.avisar('Curso creado.'); this.creando.set(false); this.nuevo.nombre = ''; this.cargar(); this.detalle.set(d); },
      error: err => this.fallar(err, 'No se pudo crear el curso.'),
    });
  }

  protected abrir(id: number): void {
    if (this.detalle()?.id_curso_anio === id) { this.detalle.set(null); return; }
    this.sinEncontrar.set([]);
    this.api.curso(id).subscribe({ next: d => this.detalle.set(d), error: err => this.fallar(err, 'No se pudo abrir el curso.') });
  }

  private actualizar(d: CursoDetalle): void {
    this.detalle.set(d);
    this.cursos.update(l => (l ?? []).map(c => c.id_curso_anio === d.id_curso_anio ? { ...c, n_estudiantes: d.n_estudiantes, docentes: d.docentes } : c));
  }

  private recargarDetalle(): void {
    const d = this.detalle();
    if (d) this.api.curso(d.id_curso_anio).subscribe({ next: x => this.actualizar(x), error: () => undefined });
  }

  protected asignarDocente(): void {
    const d = this.detalle();
    if (!d || this.docenteElegido === null) return;
    this.api.asignarDocente(d.id_curso_anio, this.docenteElegido).subscribe({
      next: x => { this.actualizar(x); this.docenteElegido = null; this.avisar('Docente asignado.'); },
      error: err => this.fallar(err, 'No se pudo asignar al docente.'),
    });
  }

  protected quitarDocente(idUsuario: number, nombre: string): void {
    const d = this.detalle();
    if (!d) return;
    this.confirmacion.set({
      titulo: `¿Quitar a ${nombre} del curso?`, boton: 'Quitar',
      texto: 'Dejará de ver este curso. Sus actividades y resultados no se borran.',
      accion: () => this.api.quitarDocente(d.id_curso_anio, idUsuario).subscribe({
        next: x => { this.actualizar(x); this.avisar('Docente quitado.'); },
        error: err => this.fallar(err, 'No se pudo quitar al docente.'),
      }),
    });
  }

  protected matricular(): void {
    const d = this.detalle();
    const lista = this.numeros.split(/[\s,;]+/).filter(Boolean);
    if (!d || !lista.length) return;
    this.api.matricular(d.id_curso_anio, lista).subscribe({
      next: r => {
        this.sinEncontrar.set(r.no_encontrados);
        this.avisar(`Matriculados: ${r.matriculados} · ya estaban: ${r.sin_cambios}.`);
        if (!r.no_encontrados.length) this.numeros = '';
        this.recargarDetalle();
      },
      error: err => this.fallar(err, 'No se pudo matricular.'),
    });
  }

  protected pedirSacar(idUsuario: number, nombre: string): void {
    const d = this.detalle();
    if (!d) return;
    this.confirmacion.set({
      titulo: `¿Sacar a ${nombre} del curso?`, boton: 'Sacar',
      texto: 'Deja de aparecer en el curso. Sus resultados anteriores se conservan y puedes matricularle de nuevo.',
      accion: () => this.api.desmatricular(d.id_curso_anio, idUsuario).subscribe({
        next: () => { this.avisar('Matrícula quitada.'); this.recargarDetalle(); },
        error: err => this.fallar(err, 'No se pudo quitar la matrícula.'),
      }),
    });
  }

  protected confirmar(): void {
    const c = this.confirmacion();
    this.confirmacion.set(null);
    c?.accion();
  }
}
