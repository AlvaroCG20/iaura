import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ActividadFilaAdmin, CursoAdmin, EstadoSala, SalaFilaAdmin, UsuarioAdmin } from '../../../core/models/admin.model';
import { TonoEtiqueta } from '../../../core/i18n/etiquetas';
import { AdminService } from '../../../core/services/admin.service';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

export const TEXTO_ESTADO_SALA: Record<EstadoSala, string> = { programada: 'Programada', activa: 'Abierta', cerrada: 'Cerrada' };
export const TONO_ESTADO_SALA: Record<EstadoSala, TonoEtiqueta> = { programada: 'primary', activa: 'success', cerrada: 'neutral' };

/** Salas (sesiones): lista y creación. Las horas se escriben en hora de Chile. */
@Component({
  selector: 'app-admin-salas',
  imports: [FormsModule, RouterLink, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Salas" subtitulo="Una sala abre una actividad a un curso con un código. Las horas son hora de Chile.">
        <button acciones type="button" class="btn btn-primary" (click)="creando.set(!creando())">Nueva sala</button>
      </app-page-header>

      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }

      @if (creando()) {
        <form class="panel" (submit)="crear($event)" novalidate>
          <h2>Nueva sala</h2>
          <div class="campos">
            <label>Actividad
              <select class="field" [(ngModel)]="nueva.id_actividad" name="act"><option [ngValue]="null">Elegir…</option>@for (a of actividades(); track a.id_actividad) { <option [ngValue]="a.id_actividad">{{ a.nombre }}</option> }</select>
            </label>
            <label>Curso
              <select class="field" [(ngModel)]="nueva.id_curso_anio" name="curso"><option [ngValue]="null">Elegir…</option>@for (c of cursos(); track c.id_curso_anio) { <option [ngValue]="c.id_curso_anio">{{ c.nombre }} {{ c.anio }}</option> }</select>
            </label>
            <label>Docente responsable
              <select class="field" [(ngModel)]="nueva.id_docente" name="doc"><option [ngValue]="null">Yo</option>@for (d of docentes(); track d.id_usuario) { <option [ngValue]="d.id_usuario">{{ d.nombre_usuario }}</option> }</select>
            </label>
            <label>Grupo del experimento
              <select class="field" [(ngModel)]="nueva.grupo" name="grupo"><option [ngValue]="null">Sin grupo</option><option>G1</option><option>G2</option><option>G3</option><option value="PAPEL">Papel</option></select>
            </label>
          </div>
          <fieldset>
            <legend>¿Cuándo?</legend>
            <label class="inline"><input type="radio" name="modo" value="ahora" [(ngModel)]="nueva.modo" /> Abrir ahora por</label>
            @if (nueva.modo === 'ahora') {
              <label>Horas<input class="field corto" type="number" min="0.5" step="0.5" [(ngModel)]="nueva.horas" name="horas" /></label>
            }
            <label class="inline"><input type="radio" name="modo" value="fechas" [(ngModel)]="nueva.modo" /> Elegir fechas (hora de Chile)</label>
            @if (nueva.modo === 'fechas') {
              <div class="campos">
                <label>Empieza<input class="field" type="datetime-local" [(ngModel)]="nueva.inicio" name="ini" /></label>
                <label>Termina<input class="field" type="datetime-local" [(ngModel)]="nueva.fin" name="fin" /></label>
              </div>
            }
          </fieldset>
          <div class="acciones"><button class="btn btn-primary" type="submit" [disabled]="ocupado() || nueva.id_actividad === null || nueva.id_curso_anio === null">Crear sala</button><button class="btn btn-ghost" type="button" (click)="creando.set(false)">Cancelar</button></div>
        </form>
      }

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar las salas." (reintentar)="cargar()" />
      } @else if (salas() === null) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else if (!salas()!.length) {
        <app-empty-state titulo="Aún no hay salas" descripcion="Crea una con «Nueva sala»." icono="play" />
      } @else {
        <div class="tabla-marco">
          <table class="tabla">
            <caption class="sr-only">Salas</caption>
            <thead><tr><th scope="col">Código</th><th scope="col">Actividad</th><th scope="col">Curso</th><th scope="col">Estado</th><th scope="col">Termina</th><th scope="col">Participantes</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (s of salas(); track s.id_sesion) {
                <tr>
                  <th scope="row" class="nombre"><code>{{ s.codigo }}</code>@if (s.grupo_exp) { <span class="grupo">{{ s.grupo_exp }}</span> }</th>
                  <td>{{ s.actividad }}</td>
                  <td>{{ s.curso }}</td>
                  <td><app-status-pill [texto]="textoEstado[s.estado]" [tono]="tonoEstado[s.estado]" /></td>
                  <td>{{ formato(s.fin_chile) }}</td>
                  <td class="num">{{ s.n_finalizaron }} / {{ s.n_participantes }}</td>
                  <td><a class="btn btn-ghost btn-sm" [routerLink]="['/admin/salas', s.id_sesion]">Abrir</a></td>
                </tr>
              }
            </tbody>
          </table>
        </div>
        <p class="ayuda">Participantes: los que terminaron / los que entraron.</p>
      }
    </div>
  `,
  styles: `
    .panel { display: grid; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .panel h2 { margin: 0; font-size: var(--step-1); }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-s); }
    fieldset { display: grid; gap: var(--space-xs); margin: 0; padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); }
    legend { padding: 0 var(--space-3xs); font-weight: 600; }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    label.inline { display: flex; align-items: center; gap: var(--space-2xs); }
    .corto { max-width: 8rem; }
    .acciones { display: flex; gap: var(--space-2xs); }
    .grupo { margin-left: var(--space-2xs); font-size: 0.75rem; color: var(--color-ink-muted); }
    .ayuda { margin: var(--space-2xs) 0 0; color: var(--color-ink-muted); font-size: var(--step--1); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    code { font-size: 1rem; font-weight: 700; letter-spacing: 0.08em; }
    .nombre { text-transform: none; letter-spacing: 0; white-space: nowrap; color: var(--color-ink); }
  `,
})
export class AdminSalasComponent {
  private readonly api = inject(AdminService);
  private readonly router = inject(Router);
  private readonly ruta = inject(ActivatedRoute);

  protected readonly textoEstado = TEXTO_ESTADO_SALA;
  protected readonly tonoEstado = TONO_ESTADO_SALA;
  protected readonly salas = signal<SalaFilaAdmin[] | null>(null);
  protected readonly actividades = signal<ActividadFilaAdmin[]>([]);
  protected readonly cursos = signal<CursoAdmin[]>([]);
  protected readonly docentes = signal<UsuarioAdmin[]>([]);
  protected readonly error = signal(false);
  protected readonly creando = signal(false);
  protected readonly ocupado = signal(false);
  protected readonly falla = signal('');

  protected nueva = { id_actividad: null as number | null, id_curso_anio: null as number | null, id_docente: null as number | null,
    grupo: null as string | null, modo: 'ahora' as 'ahora' | 'fechas', horas: 2, inicio: '', fin: '' };

  constructor() {
    this.api.actividades().subscribe({ next: a => this.actividades.set(a), error: () => undefined });
    this.api.cursos().subscribe({ next: c => this.cursos.set(c), error: () => undefined });
    this.api.usuarios({ rol: 'Docente', activo: true }).subscribe({ next: d => this.docentes.set(d), error: () => undefined });
    const act = Number(this.ruta.snapshot.queryParamMap.get('actividad'));
    if (act) { this.nueva.id_actividad = act; this.creando.set(true); }
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.api.salas().subscribe({ next: s => this.salas.set(s), error: () => this.error.set(true) });
  }

  /** «2026-11-10T09:00» → «10-11-2026 09:00» */
  protected formato(v: string | null): string {
    if (!v) return '—';
    const [f, h] = v.split('T');
    const [a, m, d] = f.split('-');
    return `${d}-${m}-${a} ${h}`;
  }

  protected crear(ev: Event): void {
    ev.preventDefault();
    this.falla.set('');
    const n = this.nueva;
    if (n.id_actividad === null || n.id_curso_anio === null) return;
    this.ocupado.set(true);
    this.api.crearSala({
      id_actividad: n.id_actividad, id_curso_anio: n.id_curso_anio, id_docente: n.id_docente, grupo_exp: n.grupo,
      ahora_horas: n.modo === 'ahora' ? Number(n.horas) : null,
      inicio: n.modo === 'fechas' ? n.inicio || null : null, fin: n.modo === 'fechas' ? n.fin || null : null,
    }).subscribe({
      next: s => { this.ocupado.set(false); void this.router.navigate(['/admin/salas', s.id_sesion]); },
      error: err => {
        this.ocupado.set(false);
        const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
        this.falla.set(typeof d === 'string' ? d : 'No se pudo crear la sala.');
      },
    });
  }
}
