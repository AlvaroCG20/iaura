import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AccesoSala, SalaDetalleAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { PermisosService } from '../../../core/services/permisos.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';
import { RespuestasPapelComponent } from './respuestas-papel';
import { TEXTO_ESTADO_SALA, TONO_ESTADO_SALA } from './salas';

interface Pendiente { titulo: string; texto: string; boton: string; accion: () => void }

/** Una sala: ¿está lista?, abrir más tiempo, cerrar, cambiar fechas y reiniciar la partida de alguien. */
@Component({
  selector: 'app-admin-sala-detalle',
  imports: [FormsModule, RouterLink, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, ConfirmDialogComponent, RespuestasPapelComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="sala() ? 'Sala ' + sala()!.codigo : 'Sala'" [subtitulo]="sala()?.actividad ?? ''" [migajas]="[{ label: 'Salas', link: '/admin/salas' }]" />

      @if (error()) {
        <app-error-state mensaje="No pudimos abrir la sala." (reintentar)="cargar()" />
      } @else if (sala(); as s) {
        @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
        @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }

        <section class="bloque" aria-label="Resumen">
          <div class="datos">
            <div><span class="et">Estado</span><app-status-pill [texto]="textoEstado[s.estado]" [tono]="tonoEstado[s.estado]" /></div>
            <div><span class="et">Código</span><code>{{ s.codigo }}</code></div>
            <div><span class="et">Curso</span>{{ s.curso }}</div>
            <div><span class="et">Docente</span>{{ s.docente ?? '—' }}</div>
            <div><span class="et">Grupo del experimento</span>{{ s.grupo_exp ?? 'Sin grupo' }}</div>
            <div><span class="et">Empieza</span>{{ formato(s.inicio_chile) }}</div>
            <div><span class="et">Termina</span>{{ formato(s.fin_chile) }}</div>
          </div>
          <p class="ayuda">Horas en hora de Chile.</p>
        </section>

        @if (s.acceso; as a) {
          <section class="bloque" aria-labelledby="acceso">
            <h2 id="acceso">¿Quiénes pueden ver esta sala?</h2>
            <p class="ayuda">Elige qué docentes de {{ s.curso }} ven esta actividad y sus resultados. Los docentes que no estén elegidos no la verán en sus listas ni en su inicio. La persona responsable de la sala siempre la ve.</p>
            @if (!a.docentes_curso.length) {
              <p class="ayuda">Este curso todavía no tiene docentes asignados. Asígnalos en Cursos.</p>
            } @else {
              <fieldset class="opciones-acceso">
                <legend class="sr-only">Quién puede ver la sala</legend>
                <label class="op"><input type="radio" name="modoAcceso" value="todos" [(ngModel)]="modoAcceso" /> Todos los docentes del curso</label>
                <label class="op"><input type="radio" name="modoAcceso" value="algunos" [(ngModel)]="modoAcceso" /> Solo los docentes que elija</label>
              </fieldset>
              @if (modoAcceso === 'algunos') {
                <ul class="docentes-acceso">
                  @for (d of a.docentes_curso; track d.id_usuario) {
                    <li>
                      <label class="op"><input type="checkbox" [checked]="elegidos().has(d.id_usuario) || d.es_responsable" [disabled]="d.es_responsable" (change)="alternar(d.id_usuario)" />
                        {{ d.nombre }} @if (d.es_responsable) { <span class="ayuda">(responsable de la sala)</span> }</label>
                    </li>
                  }
                </ul>
                @if (!hayElegidos(a)) { <p class="aviso-error">Elige al menos un docente.</p> }
              }
              <div class="acciones">
                <button type="button" class="btn btn-secondary btn-sm" [disabled]="!accesoCambiado(a) || (modoAcceso === 'algunos' && !hayElegidos(a))" (click)="guardarAcceso(a)">Guardar</button>
              </div>
            }
          </section>
        }

        <section class="bloque" aria-labelledby="prep">
          <h2 id="prep">¿Está lista?</h2>
          <ul class="lista-check">
            <li [class.ok]="s.preparacion.preguntas > 0">{{ s.preparacion.preguntas }} preguntas en la actividad</li>
            <li [class.ok]="s.preparacion.matriculados > 0">{{ s.preparacion.matriculados }} estudiantes activos en el curso</li>
            <li [class.ok]="s.preparacion.con_intereses > 0 || !s.preparacion.requiere_plantillas">{{ s.preparacion.con_intereses }} con intereses cargados @if (!s.preparacion.requiere_plantillas) { (solo importan en el grupo G3) }</li>
            @if (s.preparacion.requiere_plantillas) {
              <li [class.ok]="s.preparacion.plantillas_aprobadas > 0">{{ s.preparacion.plantillas_aprobadas }} plantillas de IA aprobadas · {{ s.preparacion.asignaciones }} asignaciones</li>
            }
            <li [class.ok]="s.estado === 'activa'">{{ s.estado === 'activa' ? 'La sala está abierta' : s.estado === 'programada' ? 'La sala aún no abre' : 'La sala está cerrada' }}</li>
          </ul>
          @if (s.preparacion.requiere_plantillas && permisos.puedeContextualizarSync()) {
            <a class="btn btn-secondary btn-sm" [routerLink]="['/docente/contextualizacion', s.id_sesion]">Ir a Contextualización</a>
          }
        </section>

        @if (s.grupo_exp === 'PAPEL') {
          <app-respuestas-papel [idSesion]="s.id_sesion" (importado)="cargar()" />
        }

        <section class="bloque" aria-labelledby="acc">
          <h2 id="acc">Acciones</h2>
          <div class="acciones">
            <label class="inline">Abrir más tiempo:
              <select class="field corto" [(ngModel)]="horasExtra" name="extra" aria-label="Horas a agregar"><option [ngValue]="1">1 hora</option><option [ngValue]="2">2 horas</option><option [ngValue]="6">6 horas</option><option [ngValue]="24">1 día</option><option [ngValue]="168">1 semana</option></select>
            </label>
            <button type="button" class="btn btn-secondary btn-sm" (click)="extender()">{{ s.estado === 'cerrada' ? 'Reabrir' : 'Agregar tiempo' }}</button>
            @if (s.estado !== 'cerrada') { <button type="button" class="btn btn-danger btn-sm" (click)="pedirCerrar()">Cerrar ahora</button> }
          </div>
          <div class="campos">
            <label>Empieza (Chile)<input class="field" type="datetime-local" [(ngModel)]="inicio" name="ini" /></label>
            <label>Termina (Chile)<input class="field" type="datetime-local" [(ngModel)]="fin" name="fin" /></label>
          </div>
          <div class="acciones"><button type="button" class="btn btn-secondary btn-sm" (click)="guardarFechas()">Guardar fechas</button>
            <button type="button" class="btn btn-ghost btn-sm" [disabled]="s.n_participantes > 0" (click)="pedirBorrar()">Borrar sala</button>
            @if (s.n_participantes > 0) { <span class="ayuda">Tiene partidas: no se puede borrar, ciérrala.</span> }
          </div>
          <p class="ayuda">Cerrar calcula las estadísticas del curso. Quien no envió la actividad no entra a los resultados.</p>
        </section>

        <section class="bloque" aria-labelledby="grp">
          <h2 id="grp">Grupo del experimento</h2>
          <div class="acciones">
            <label class="inline">Asignar grupo:
              <select class="field corto" [(ngModel)]="grupo" name="grupo" aria-label="Grupo del experimento" [disabled]="grupoBloqueado()">
                <option [ngValue]="null">Sin grupo</option><option value="G1">G1</option><option value="G2">G2</option><option value="G3">G3</option><option value="PAPEL">Papel</option>
              </select>
            </label>
            <button type="button" class="btn btn-secondary btn-sm" [disabled]="grupoBloqueado() || grupo === s.grupo_exp" (click)="guardarGrupo()">Guardar grupo</button>
          </div>
          @if (grupoBloqueado()) {
            <p class="ayuda">La sala ya tiene partidas o plantillas asignadas: el grupo no se puede cambiar.</p>
          } @else {
            <p class="ayuda">G3 usa la contextualización con IA según los intereses; G1 y G2 muestran las preguntas originales; «Papel» es una prueba impresa cuyas respuestas se importan desde un CSV (no se juega).</p>
          }
        </section>

        <section class="bloque" aria-labelledby="part">
          <h2 id="part">Participantes ({{ s.n_participantes }})</h2>
          @if (s.participantes.length) {
            <div class="tabla-marco">
              <table class="tabla">
                <caption class="sr-only">Participantes de la sala</caption>
                <thead><tr><th scope="col">Nombre</th><th scope="col">N.º</th><th scope="col">Avance</th><th scope="col">Estado</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
                <tbody>
                  @for (p of s.participantes; track p.id_usuario) {
                    <tr>
                      <th scope="row" class="nombre">{{ p.nombre }}</th>
                      <td class="num">{{ p.numero_estudiante }}</td>
                      <td>@if (s.grupo_exp === 'PAPEL') { {{ p.correctas ?? 0 }} de {{ p.total_preguntas ?? '—' }} correctas } @else { {{ p.descubiertas ?? 0 }} / {{ p.total_preguntas ?? '—' }} vistas }</td>
                      <td><app-status-pill [texto]="p.finalizo ? (s.grupo_exp === 'PAPEL' ? 'Importado' : 'Envió') : 'No ha enviado'" [tono]="p.finalizo ? 'success' : 'warning'" /></td>
                      <td><button type="button" class="btn btn-ghost btn-sm" (click)="pedirReiniciar(p.id_usuario, p.nombre)">{{ s.grupo_exp === 'PAPEL' ? 'Quitar respuestas' : 'Reiniciar partida' }}</button></td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          } @else { <p class="ayuda">Nadie ha entrado todavía.</p> }
        </section>
      } @else {
        <app-skeleton variante="row" [cantidad]="5" />
      }
    </div>

    <app-confirm-dialog [open]="pendiente() !== null" [title]="pendiente()?.titulo ?? ''" [description]="pendiente()?.texto ?? ''"
      [confirmLabel]="pendiente()?.boton ?? 'Confirmar'" cancelLabel="Cancelar" variant="danger" (confirm)="confirmar()" (cancel)="pendiente.set(null)" />
  `,
  styles: `
    .bloque { display: grid; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .bloque h2 { margin: 0; font-size: var(--step-1); }
    .opciones-acceso { display: grid; gap: var(--space-3xs); margin: 0; padding: 0; border: 0; }
    .docentes-acceso { display: grid; gap: var(--space-3xs); margin: 0; padding-left: var(--space-m); list-style: none; }
    .op { display: flex; align-items: center; gap: var(--space-2xs); font-size: 0.9375rem; cursor: pointer; }
    .datos { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: var(--space-s); }
    .datos > div { display: grid; gap: var(--space-3xs); }
    .et { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--color-ink-muted); }
    code { font-size: 1.125rem; font-weight: 700; letter-spacing: 0.1em; }
    .lista-check { margin: 0; padding: 0; list-style: none; display: grid; gap: var(--space-3xs); }
    .lista-check li::before { content: '○ '; color: var(--color-warning-ink); }
    .lista-check li.ok::before { content: '✓ '; color: var(--color-success-ink); }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-2xs); align-items: center; }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-s); }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    label.inline { display: flex; align-items: center; gap: var(--space-2xs); }
    .corto { max-width: 9rem; }
    .ayuda { margin: 0; color: var(--color-ink-muted); font-size: var(--step--1); }
    .mensaje { margin: 0 0 var(--space-xs); color: var(--color-success-ink); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
  `,
})
export class AdminSalaDetalleComponent {
  private readonly api = inject(AdminService);
  private readonly router = inject(Router);
  private readonly ruta = inject(ActivatedRoute);
  protected readonly permisos = inject(PermisosService);

  protected readonly textoEstado = TEXTO_ESTADO_SALA;
  protected readonly tonoEstado = TONO_ESTADO_SALA;
  protected readonly sala = signal<SalaDetalleAdmin | null>(null);
  protected readonly error = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly pendiente = signal<Pendiente | null>(null);

  protected horasExtra = 2;
  protected grupo: string | null = null;
  protected modoAcceso: 'todos' | 'algunos' = 'todos';
  protected readonly elegidos = signal<Set<number>>(new Set());
  protected inicio = '';
  protected fin = '';

  constructor() { this.cargar(); }

  private get id(): number { return Number(this.ruta.snapshot.paramMap.get('id')); }

  protected cargar(): void {
    this.error.set(false);
    this.api.sala(this.id).subscribe({ next: s => this.aplicar(s), error: () => this.error.set(true) });
  }

  private aplicar(s: SalaDetalleAdmin): void {
    this.sala.set(s);
    this.grupo = s.grupo_exp ?? null;
    this.modoAcceso = s.acceso?.restringida ? 'algunos' : 'todos';
    this.elegidos.set(new Set(s.acceso?.ids_docentes ?? []));
    this.inicio = s.inicio_chile ?? '';
    this.fin = s.fin_chile ?? '';
  }

  protected formato(v: string | null): string {
    if (!v) return '—';
    const [f, h] = v.split('T');
    const [a, m, d] = f.split('-');
    return `${d}-${m}-${a} ${h}`;
  }

  private motivo(err: unknown, por: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : por;
  }

  private ok(s: SalaDetalleAdmin, texto: string): void { this.aplicar(s); this.mensaje.set(texto); this.falla.set(''); }
  private mal(err: unknown, por: string): void { this.mensaje.set(''); this.falla.set(this.motivo(err, por)); }

  protected extender(): void {
    this.api.extenderSala(this.id, Number(this.horasExtra)).subscribe({ next: s => this.ok(s, 'Tiempo agregado.'), error: e => this.mal(e, 'No se pudo agregar tiempo.') });
  }

  protected guardarFechas(): void {
    this.api.actualizarSala(this.id, { inicio: this.inicio, fin: this.fin }).subscribe({ next: s => this.ok(s, 'Fechas guardadas.'), error: e => this.mal(e, 'No se pudieron guardar las fechas.') });
  }

  protected alternar(id: number): void {
    const nuevo = new Set(this.elegidos());
    if (!nuevo.delete(id)) nuevo.add(id);
    this.elegidos.set(nuevo);
  }

  /** Quienes quedarán con acceso en modo «algunos»: los marcados y quien tiene la sala a su cargo (siempre la ve). */
  private idsAcceso(a: AccesoSala): number[] {
    const responsables = a.docentes_curso.filter(d => d.es_responsable).map(d => d.id_usuario);
    return [...new Set([...this.elegidos(), ...responsables])].filter(i => a.docentes_curso.some(d => d.id_usuario === i)).sort((x, y) => x - y);
  }

  protected hayElegidos(a: AccesoSala): boolean { return this.idsAcceso(a).length > 0; }

  protected accesoCambiado(a: AccesoSala): boolean {
    if (this.modoAcceso === 'todos') return a.restringida;
    return !a.restringida || this.idsAcceso(a).join() !== [...a.ids_docentes].sort((x, y) => x - y).join();
  }

  protected guardarAcceso(a: AccesoSala): void {
    const ids = this.modoAcceso === 'todos' ? [] : this.idsAcceso(a);
    this.api.cambiarAccesoSala(this.id, ids).subscribe({
      next: s => this.ok(s, ids.length ? 'Listo: solo los docentes elegidos ven esta sala.' : 'Listo: todos los docentes del curso ven esta sala.'),
      error: e => this.mal(e, 'No se pudo guardar quién ve la sala.'),
    });
  }

  protected grupoBloqueado(): boolean {
    const s = this.sala();
    return !s || s.n_participantes > 0 || s.preparacion.asignaciones > 0;
  }

  protected guardarGrupo(): void {
    this.api.actualizarSala(this.id, { grupo_exp: this.grupo }).subscribe({
      next: s => this.ok(s, this.grupo ? `Grupo ${this.grupo} asignado.` : 'Sala sin grupo.'),
      error: e => this.mal(e, 'No se pudo cambiar el grupo.'),
    });
  }

  protected pedirCerrar(): void {
    this.pendiente.set({
      titulo: '¿Cerrar la sala ahora?', boton: 'Cerrar sala',
      texto: 'Nadie podrá seguir jugando y se calculan las estadísticas. Si te equivocas, puedes reabrirla agregando tiempo.',
      accion: () => this.api.cerrarSala(this.id).subscribe({ next: s => this.ok(s, 'Sala cerrada.'), error: e => this.mal(e, 'No se pudo cerrar la sala.') }),
    });
  }

  protected pedirReiniciar(idUsuario: number, nombre: string): void {
    this.pendiente.set({
      titulo: `¿Reiniciar la partida de ${nombre}?`, boton: 'Reiniciar',
      texto: 'Se borran sus respuestas en esta sala para que pueda jugar de nuevo. No se puede deshacer.',
      accion: () => this.api.reiniciarParticipacion(this.id, idUsuario).subscribe({ next: s => this.ok(s, 'Partida reiniciada.'), error: e => this.mal(e, 'No se pudo reiniciar.') }),
    });
  }

  protected pedirBorrar(): void {
    this.pendiente.set({
      titulo: '¿Borrar esta sala?', boton: 'Borrar',
      texto: 'Se elimina la sala y su código. Solo es posible porque nadie ha jugado.',
      accion: () => this.api.eliminarSala(this.id).subscribe({ next: () => void this.router.navigate(['/admin/salas']), error: e => this.mal(e, 'No se pudo borrar la sala.') }),
    });
  }

  protected confirmar(): void {
    const p = this.pendiente();
    this.pendiente.set(null);
    p?.accion();
  }
}
