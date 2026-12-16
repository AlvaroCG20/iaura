import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { ClaveEntregada, CursoAdmin, ResultadoImportacion, ResultadoPlantillaEstudiantes, UsuarioAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';
import { ClavesEntregadasComponent } from '../claves-entregadas';

type Panel = null | 'crear' | 'importar' | 'plantilla';

/** Administración de personas: crear, importar listas, activar/desactivar, cambiar claves y permisos. */
@Component({
  selector: 'app-admin-usuarios',
  imports: [FormsModule, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent, ConfirmDialogComponent, ClavesEntregadasComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Usuarios" subtitulo="Crea cuentas, cambia claves y decide quién puede entrar.">
        <button acciones type="button" class="btn btn-primary" (click)="abrir('crear')">Nueva persona</button>
        <button acciones type="button" class="btn btn-secondary" (click)="abrir('plantilla')">Cargar estudiantes</button>
        <button acciones type="button" class="btn btn-ghost" (click)="abrir('importar')">Pegar una lista</button>
      </app-page-header>

      @if (claves(); as c) {
        <app-claves-entregadas [titulo]="c.titulo" [filas]="c.filas" (cerrar)="claves.set(null)" />
      }
      @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }

      @if (panel() === 'crear') {
        <form class="panel" (submit)="crear($event)" novalidate>
          <h2>Nueva persona</h2>
          <div class="campos">
            <label>N.º de estudiante<input class="field" [(ngModel)]="nuevo.numero" name="numero" inputmode="numeric" maxlength="12" required /></label>
            <label>Nombre<input class="field" [(ngModel)]="nuevo.nombre" name="nombre" required /></label>
            <label>Rol
              <select class="field" [(ngModel)]="nuevo.rol" name="rol"><option value="Alumno">Estudiante</option><option value="Docente">Docente</option></select>
            </label>
            <label>Curso (opcional)
              <select class="field" [(ngModel)]="nuevo.curso" name="curso"><option [ngValue]="null">Sin curso</option>@for (c of cursos(); track c.id_curso_anio) { <option [ngValue]="c.id_curso_anio">{{ c.nombre }} {{ c.anio }}</option> }</select>
            </label>
            <label>Clave (opcional)<input class="field" [(ngModel)]="nuevo.clave" name="clave" autocomplete="off" placeholder="Si la dejas vacía se genera una" /></label>
          </div>
          <div class="acciones"><button class="btn btn-primary" type="submit" [disabled]="ocupado()">Crear</button><button class="btn btn-ghost" type="button" (click)="panel.set(null)">Cancelar</button></div>
        </form>
      }

      @if (panel() === 'plantilla') {
        <section class="panel" aria-labelledby="t-plantilla">
          <h2 id="t-plantilla">Cargar estudiantes con una plantilla</h2>
          <ol class="pasos">
            <li>Descarga la plantilla y ábrela con Excel.</li>
            <li>Escribe una fila por estudiante: <strong>número, nombre completo y curso</strong> (el nombre del curso, como «1º Medio A»). Así un mismo archivo sirve para varios cursos. Los cursos deben existir antes, en <em>Cursos</em>.</li>
            <li>Súbela aquí, revisa lo que va a pasar y confirma. Cada estudiante nuevo recibe una clave que verás <strong>una sola vez</strong>.</li>
          </ol>
          <div class="campos">
            <div><button type="button" class="btn btn-secondary" (click)="descargarPlantilla()">Descargar plantilla</button></div>
            <label>Archivo llenado (.csv)
              <input class="field" type="file" accept=".csv,text/csv" (change)="leerArchivo($event)" />
            </label>
            <label>Curso para las filas que no traen uno (opcional)
              <select class="field" [ngModel]="cursoPlantilla()" (ngModelChange)="cursoPlantilla.set($event); cambiarTextoPlantilla(textoPlantilla())" name="cursoPlantilla">
                <option [ngValue]="null">Ninguno</option>
                @for (c of cursos(); track c.id_curso_anio) { <option [ngValue]="c.id_curso_anio">{{ c.nombre }} {{ c.anio }}</option> }
              </select>
            </label>
          </div>
          <label>O pega aquí el contenido
            <textarea class="field" rows="4" [ngModel]="textoPlantilla()" (ngModelChange)="cambiarTextoPlantilla($event)" name="textoPlantilla" placeholder="Número de estudiante;Nombre completo;Curso"></textarea>
          </label>
          <div class="acciones">
            <button type="button" class="btn btn-secondary" [disabled]="!textoPlantilla().trim() || ocupado()" (click)="revisarPlantilla()">Revisar</button>
            <button type="button" class="btn btn-primary" [disabled]="!puedeImportarPlantilla() || ocupado()" (click)="importarPlantilla()">Importar</button>
            <button type="button" class="btn btn-ghost" (click)="panel.set(null)">Cerrar</button>
          </div>

          @if (vistaPlantilla(); as v) {
            <p class="resumen" role="status">
              <strong>{{ v.aplicado ? 'Importado' : 'Vista previa' }}:</strong>
              {{ v.resumen.nuevos }} {{ v.resumen.nuevos === 1 ? 'estudiante nuevo' : 'estudiantes nuevos' }}
              · {{ v.resumen.existentes }} ya {{ v.resumen.existentes === 1 ? 'existía' : 'existían' }}
              @if (v.resumen.con_error) { · {{ v.resumen.con_error }} con error (no se importan) }
              @if (v.resumen.con_aviso) { · {{ v.resumen.con_aviso }} con aviso }
            </p>
            <div class="tabla-marco">
              <table class="tabla tabla-apilada">
                <caption class="sr-only">Filas de la plantilla de estudiantes</caption>
                <thead><tr><th scope="col">Línea</th><th scope="col">N.º</th><th scope="col">Nombre</th><th scope="col">Curso</th><th scope="col">Qué pasará</th></tr></thead>
                <tbody>
                  @for (f of v.filas; track f.linea) {
                    <tr>
                      <td class="num" data-etiqueta="Línea">{{ f.linea }}</td>
                      <td class="num" data-etiqueta="N.º">{{ f.numero || '—' }}</td>
                      <th scope="row" class="nombre">{{ f.nombre || '—' }}</th>
                      <td data-etiqueta="Curso">{{ f.curso ?? '—' }}</td>
                      <td data-etiqueta="Qué pasará">
                        <div class="estado">
                        <app-status-pill [texto]="f.estado === 'nuevo' ? (v.aplicado ? 'Creado' : 'Se creará') : f.estado === 'existente' ? 'Ya existe' : 'Con error'"
                          [tono]="f.estado === 'error' ? 'danger' : f.estado === 'nuevo' ? 'success' : 'neutral'" />
                        @for (e of f.errores; track e) { <span class="aviso-error">{{ e }}</span> }
                        @for (a of f.avisos; track a) { <span class="ayuda">{{ a }}</span> }
                        </div>
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
            @if (v.resumen.con_error && !v.aplicado) { <p class="ayuda">Las filas con error no se importan: corrígelas en el archivo y vuelve a subirlo, o impórtalas después.</p> }
          }
        </section>
      }

      @if (panel() === 'importar') {
        <form class="panel" (submit)="importar($event)" novalidate>
          <h2>Importar una lista</h2>
          <p class="ayuda">Escribe o pega una persona por línea: <code>numero,nombre</code>. Se les crea una clave a cada una y las que ya existen se omiten.</p>
          <div class="campos">
            <label>Rol
              <select class="field" [(ngModel)]="imp.rol" name="irol"><option value="Alumno">Estudiantes</option><option value="Docente">Docentes</option></select>
            </label>
            <label>Matricular en el curso (opcional)
              <select class="field" [(ngModel)]="imp.curso" name="icurso"><option [ngValue]="null">No matricular</option>@for (c of cursos(); track c.id_curso_anio) { <option [ngValue]="c.id_curso_anio">{{ c.nombre }} {{ c.anio }}</option> }</select>
            </label>
          </div>
          <label>Lista<textarea class="field" rows="8" [(ngModel)]="imp.texto" name="texto" placeholder="9001,Ana Pérez&#10;9002,Beto Soto"></textarea></label>
          <div class="acciones"><button class="btn btn-primary" type="submit" [disabled]="ocupado() || !imp.texto.trim()">Importar</button><button class="btn btn-ghost" type="button" (click)="panel.set(null)">Cancelar</button></div>
          @if (resultado(); as r) {
            <p class="mensaje">Creadas: {{ r.creados.length }} · ya existían: {{ r.existentes.length }} · con error: {{ r.errores.length }}</p>
            @for (e of r.errores; track e.linea) { <p class="aviso-error">Línea {{ e.linea }}: {{ e.motivo }}</p> }
          }
        </form>
      }

      @if (cambioClave(); as u) {
        <form class="panel" (submit)="aplicarClave($event)" novalidate>
          <h2>Cambiar la clave de {{ u.nombre_usuario }}</h2>
          <p class="ayuda">Escribe la clave que quieras (mínimo 4 caracteres) o déjala vacía para que se genere una. La anterior deja de servir.</p>
          <label>Clave nueva<input class="field" [(ngModel)]="claveNueva" name="clavenueva" autocomplete="off" placeholder="Vacía = generar una" /></label>
          <div class="acciones"><button class="btn btn-primary" type="submit" [disabled]="ocupado()">Cambiar clave</button><button class="btn btn-ghost" type="button" (click)="cambioClave.set(null)">Cancelar</button></div>
        </form>
      }

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar las personas." (reintentar)="cargar()" />
      } @else if (usuarios() === null) {
        <app-skeleton variante="row" [cantidad]="6" />
      } @else {
        <div class="filtros">
          <label>Buscar<input class="field" type="search" [ngModel]="q()" (ngModelChange)="q.set($event); cargar()" placeholder="Nombre o número" /></label>
          <label>Rol<select class="field" [ngModel]="rol()" (ngModelChange)="rol.set($event); cargar()"><option value="">Todos</option><option value="Alumno">Estudiantes</option><option value="Docente">Docentes</option></select></label>
          <label>Estado<select class="field" [ngModel]="estado()" (ngModelChange)="estado.set($event); cargar()"><option value="">Todos</option><option value="activo">Activos</option><option value="inactivo">Desactivados</option></select></label>
        </div>

        @if (usuarios()!.length) {
          <p class="conteo" aria-live="polite">{{ usuarios()!.length }} {{ usuarios()!.length === 1 ? 'persona' : 'personas' }}</p>
          <div class="tabla-marco">
            <table class="tabla tabla-apilada">
              <caption class="sr-only">Personas de la plataforma</caption>
              <thead><tr><th scope="col">Nombre</th><th scope="col">N.º</th><th scope="col">Rol</th><th scope="col">Cursos</th><th scope="col">Estado</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
              <tbody>
                @for (u of usuarios(); track u.id_usuario) {
                  <tr>
                    <th scope="row" class="nombre">
                      @if (editando() === u.id_usuario) {
                        <input class="field" [(ngModel)]="borrador" [name]="'n' + u.id_usuario" (keydown.enter)="guardarNombre(u)" aria-label="Nombre" />
                      } @else { {{ u.nombre_usuario }} }
                    </th>
                    <td class="num" data-etiqueta="N.º">{{ u.numero_estudiante }}</td>
                    <td data-etiqueta="Rol">{{ u.rol === 'Alumno' ? 'Estudiante' : u.rol }}
                      @if (u.es_admin) { <app-status-pill texto="Administrador" tono="primary" /> }
                      @if (u.puede_usar_ia) { <app-status-pill texto="IA" tono="success" /> }
                    </td>
                    <td data-etiqueta="Cursos">{{ u.cursos.join(', ') || '—' }}</td>
                    <td data-etiqueta="Estado"><app-status-pill [texto]="u.activo ? 'Activa' : 'Desactivada'" [tono]="u.activo ? 'success' : 'neutral'" /></td>
                    <td class="acciones-fila">
                      @if (editando() === u.id_usuario) {
                        <button type="button" class="btn btn-primary btn-sm" (click)="guardarNombre(u)">Guardar</button>
                        <button type="button" class="btn btn-ghost btn-sm" (click)="editando.set(null)">Cancelar</button>
                      } @else {
                        <button type="button" class="btn btn-ghost btn-sm" (click)="editar(u)">Editar nombre</button>
                        <button type="button" class="btn btn-ghost btn-sm" (click)="pedirClave(u)">Cambiar clave</button>
                        <button type="button" class="btn btn-ghost btn-sm" (click)="pedirActivo(u)">{{ u.activo ? 'Desactivar' : 'Activar' }}</button>
                        @if (u.rol === 'Docente') {
                          <button type="button" class="btn btn-ghost btn-sm" (click)="permiso(u, 'puede_usar_ia')">{{ u.puede_usar_ia ? 'Quitar IA' : 'Dar IA' }}</button>
                          <button type="button" class="btn btn-ghost btn-sm" (click)="permiso(u, 'es_admin')">{{ u.es_admin ? 'Quitar admin' : 'Hacer admin' }}</button>
                        }
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        } @else {
          <app-empty-state titulo="No hay personas para mostrar" descripcion="Prueba con otra búsqueda o crea una nueva." icono="users" />
        }
      }
    </div>

    <app-confirm-dialog [open]="confirmacion() !== null" [title]="confirmacion()?.titulo ?? ''" [description]="confirmacion()?.texto ?? ''"
      [confirmLabel]="confirmacion()?.boton ?? 'Confirmar'" cancelLabel="Cancelar" [variant]="confirmacion()?.peligro ? 'danger' : 'primary'"
      (confirm)="confirmar()" (cancel)="confirmacion.set(null)" />
  `,
  styles: `
    .panel { display: grid; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .panel h2 { margin: 0; font-size: var(--step-1); }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-s); }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    .acciones, .acciones-fila { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .ayuda { margin: 0; color: var(--color-ink-muted); }
    .mensaje { margin: 0 0 var(--space-xs); color: var(--color-success-ink); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    .pasos { margin: 0; padding-left: var(--space-m); color: var(--color-ink-muted); }
    .resumen { margin: 0; }
    .estado { display: grid; justify-items: start; gap: var(--space-3xs); min-width: 0; }
    .estado .aviso-error, .estado .ayuda { margin: 0; font-size: 0.8125rem; }
    input[type='file'] { width: 100%; min-width: 0; max-width: 100%; }
    .conteo { margin: 0 0 var(--space-2xs); color: var(--color-ink-muted); font-size: var(--step--1); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
  `,
})
export class AdminUsuariosComponent {
  private readonly api = inject(AdminService);

  protected readonly usuarios = signal<UsuarioAdmin[] | null>(null);
  protected readonly cursos = signal<CursoAdmin[]>([]);
  protected readonly error = signal(false);
  protected readonly ocupado = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly panel = signal<Panel>(null);
  protected readonly claves = signal<{ titulo: string; filas: ClaveEntregada[] } | null>(null);
  protected readonly resultado = signal<ResultadoImportacion | null>(null);
  protected readonly vistaPlantilla = signal<ResultadoPlantillaEstudiantes | null>(null);
  protected readonly textoPlantilla = signal('');
  protected readonly cursoPlantilla = signal<number | null>(null);
  /** La vista previa corresponde al texto actual y tiene al menos una fila sin errores. */
  protected readonly puedeImportarPlantilla = signal(false);
  protected readonly editando = signal<number | null>(null);
  protected readonly cambioClave = signal<UsuarioAdmin | null>(null);
  protected claveNueva = '';
  protected readonly confirmacion = signal<{ titulo: string; texto: string; boton: string; peligro: boolean; accion: () => void } | null>(null);

  protected readonly q = signal('');
  protected readonly rol = signal('');
  protected readonly estado = signal('');
  protected borrador = '';
  protected nuevo = { numero: '', nombre: '', rol: 'Alumno' as 'Alumno' | 'Docente', curso: null as number | null, clave: '' };
  protected imp = { texto: '', rol: 'Alumno' as 'Alumno' | 'Docente', curso: null as number | null };

  protected readonly hayFiltros = computed(() => !!(this.q() || this.rol() || this.estado()));

  constructor() {
    this.api.cursos().subscribe({ next: c => this.cursos.set(c), error: () => undefined });
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    const estado = this.estado();
    this.api.usuarios({
      q: this.q().trim() || undefined, rol: this.rol() || undefined,
      activo: estado ? estado === 'activo' : undefined,
    }).subscribe({ next: u => this.usuarios.set(u), error: () => this.error.set(true) });
  }

  protected abrir(p: Panel): void {
    this.panel.set(p);
    this.resultado.set(null);
    this.falla.set('');
  }

  private motivo(err: unknown, porDefecto: string): string {
    const detalle = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof detalle === 'string' ? detalle : porDefecto;
  }

  protected crear(ev: Event): void {
    ev.preventDefault();
    this.falla.set('');
    this.ocupado.set(true);
    this.api.crearUsuario({
      numero_estudiante: this.nuevo.numero.trim(), nombre_usuario: this.nuevo.nombre.trim(), rol: this.nuevo.rol,
      id_curso_anio: this.nuevo.curso, clave: this.nuevo.clave.trim() || null,
    }).subscribe({
      next: r => {
        this.ocupado.set(false);
        this.claves.set({ titulo: 'Persona creada', filas: [{ numero_estudiante: r.usuario.numero_estudiante, nombre: r.usuario.nombre_usuario, clave: r.clave }] });
        this.nuevo = { numero: '', nombre: '', rol: 'Alumno', curso: null, clave: '' };
        this.panel.set(null);
        this.cargar();
      },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo crear a la persona.')); },
    });
  }

  protected importar(ev: Event): void {
    ev.preventDefault();
    this.falla.set('');
    this.ocupado.set(true);
    this.api.importarUsuarios(this.imp.texto, this.imp.rol, this.imp.curso).subscribe({
      next: r => {
        this.ocupado.set(false);
        this.resultado.set(r);
        if (r.creados.length) this.claves.set({ titulo: `${r.creados.length} claves nuevas`, filas: r.creados });
        this.cargar();
      },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo importar la lista.')); },
    });
  }

  // ---- plantilla CSV de estudiantes
  protected descargarPlantilla(): void {
    this.api.plantillaEstudiantes().subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'plantilla-estudiantes.csv';
        a.click();
        URL.revokeObjectURL(url);
        this.mensaje.set('Plantilla descargada. Ábrela con Excel, llénala y vuelve a subirla.');
        this.falla.set('');
      },
      error: err => this.falla.set(this.motivo(err, 'No se pudo descargar la plantilla.')),
    });
  }

  protected async leerArchivo(ev: Event): Promise<void> {
    const archivo = (ev.target as HTMLInputElement).files?.[0];
    if (!archivo) return;
    const bytes = await archivo.arrayBuffer();
    let texto: string;
    try { texto = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
    catch { texto = new TextDecoder('windows-1252').decode(bytes); } // Excel a veces guarda así: se conservan las tildes
    this.cambiarTextoPlantilla(texto);
  }

  protected cambiarTextoPlantilla(texto: string): void {
    this.textoPlantilla.set(texto);
    this.vistaPlantilla.set(null);
    this.puedeImportarPlantilla.set(false);
  }

  protected revisarPlantilla(): void {
    this.falla.set('');
    this.mensaje.set('');
    this.ocupado.set(true);
    this.api.importarPlantillaEstudiantes(this.textoPlantilla(), false, this.cursoPlantilla()).subscribe({
      next: r => { this.ocupado.set(false); this.vistaPlantilla.set(r); this.puedeImportarPlantilla.set(r.resumen.nuevos + r.resumen.existentes > 0); },
      error: err => { this.ocupado.set(false); this.puedeImportarPlantilla.set(false); this.falla.set(this.motivo(err, 'No se pudo revisar el archivo.')); },
    });
  }

  protected importarPlantilla(): void {
    this.falla.set('');
    this.ocupado.set(true);
    this.api.importarPlantillaEstudiantes(this.textoPlantilla(), true, this.cursoPlantilla()).subscribe({
      next: r => {
        this.ocupado.set(false);
        this.vistaPlantilla.set(r);
        this.puedeImportarPlantilla.set(false);
        if (r.claves.length) this.claves.set({ titulo: `${r.claves.length} ${r.claves.length === 1 ? 'clave nueva' : 'claves nuevas'}`, filas: r.claves });
        this.mensaje.set('Estudiantes importados.');
        this.cargar();
      },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo importar.')); },
    });
  }

  protected editar(u: UsuarioAdmin): void { this.borrador = u.nombre_usuario; this.editando.set(u.id_usuario); }

  protected guardarNombre(u: UsuarioAdmin): void {
    this.cambiar(u, { nombre_usuario: this.borrador }, 'Nombre actualizado.');
    this.editando.set(null);
  }

  protected pedirClave(u: UsuarioAdmin): void {
    this.falla.set('');
    this.claveNueva = '';
    this.cambioClave.set(u);
  }

  protected aplicarClave(ev: Event): void {
    ev.preventDefault();
    const u = this.cambioClave();
    if (!u) return;
    this.ocupado.set(true);
    this.api.cambiarClave(u.id_usuario, this.claveNueva || null).subscribe({
      next: r => {
        this.ocupado.set(false);
        this.cambioClave.set(null);
        this.claves.set({ titulo: 'Clave nueva', filas: [{ numero_estudiante: u.numero_estudiante, nombre: u.nombre_usuario, clave: r.clave }] });
      },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo cambiar la clave.')); },
    });
  }

  protected pedirActivo(u: UsuarioAdmin): void {
    if (!u.activo) { this.cambiar(u, { activo: true }, 'Cuenta activada.'); return; }
    this.confirmacion.set({
      titulo: `¿Desactivar a ${u.nombre_usuario}?`, boton: 'Desactivar', peligro: true,
      texto: 'No podrá entrar a la plataforma. Sus datos y resultados se conservan, y puedes activarla de nuevo cuando quieras.',
      accion: () => this.cambiar(u, { activo: false }, 'Cuenta desactivada.'),
    });
  }

  protected permiso(u: UsuarioAdmin, cual: 'puede_usar_ia' | 'es_admin'): void {
    this.cambiar(u, { [cual]: !u[cual] }, 'Permiso actualizado.');
  }

  protected confirmar(): void {
    const c = this.confirmacion();
    this.confirmacion.set(null);
    c?.accion();
  }

  private cambiar(u: UsuarioAdmin, cambios: Parameters<AdminService['actualizarUsuario']>[1], ok: string): void {
    this.falla.set('');
    this.mensaje.set('');
    this.api.actualizarUsuario(u.id_usuario, cambios).subscribe({
      next: nuevo => { this.mensaje.set(ok); this.usuarios.update(l => (l ?? []).map(x => x.id_usuario === nuevo.id_usuario ? nuevo : x)); },
      error: err => this.falla.set(this.motivo(err, 'No se pudo guardar el cambio.')),
    });
  }
}
