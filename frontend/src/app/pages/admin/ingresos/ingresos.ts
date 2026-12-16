import { ChangeDetectionStrategy, Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { FiltrosIngresos, IngresosAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

const FORMATO = new Intl.DateTimeFormat('es-CL', { timeZone: 'America/Santiago', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });

/** «08-11-2026 17:05» en hora de Chile, o «—» si no hay fecha. */
export function fechaHora(iso: string | null | undefined): string {
  return iso ? FORMATO.format(new Date(iso)).replace(',', '') : '—';
}

export const etiquetaCanal = (c: string | null): string => (c === 'juego' ? 'Juego' : c === 'web' ? 'Web' : '—');
export const etiquetaRol = (r: string): string => (r === 'Alumno' ? 'Estudiante' : r);

/** Quién ha entrado a la plataforma (web o juego), cuándo y desde qué tipo de dispositivo. Solo lectura. */
@Component({
  selector: 'app-admin-ingresos',
  imports: [FormsModule, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Ingresos" subtitulo="Quién entró a la plataforma, cuándo y desde qué tipo de dispositivo. No se guarda la IP." />

      <form class="filtros" (submit)="$event.preventDefault(); cargar()">
        <label>Período
          <select class="field" [(ngModel)]="filtros.dias" name="dias" (ngModelChange)="cargar()">
            <option [ngValue]="1">Último día</option><option [ngValue]="7">Últimos 7 días</option>
            <option [ngValue]="30">Últimos 30 días</option><option [ngValue]="0">Todo</option>
          </select>
        </label>
        <label>Por dónde
          <select class="field" [(ngModel)]="filtros.canal" name="canal" (ngModelChange)="cargar()">
            <option value="">Web y juego</option><option value="web">Solo web</option><option value="juego">Solo juego</option>
          </select>
        </label>
        <label>Rol
          <select class="field" [(ngModel)]="filtros.rol" name="rol" (ngModelChange)="cargar()">
            <option value="">Todos</option><option value="Alumno">Estudiantes</option><option value="Docente">Docentes</option>
          </select>
        </label>
        <label>Buscar
          <input class="field" type="search" [(ngModel)]="filtros.q" name="q" placeholder="Nombre o N.º de estudiante" />
        </label>
        <button class="btn btn-secondary" type="submit">Buscar</button>
      </form>

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar los ingresos." (reintentar)="cargar()" />
      } @else if (datos() === null) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else {
        @let d = datos()!;
        <div class="resumen">
          <div class="dato"><span class="etq">Ingresos</span><strong>{{ d.total }}</strong></div>
          <div class="dato"><span class="etq">Personas que entraron</span><strong>{{ d.personas_que_entraron }}</strong></div>
          <div class="dato"><span class="etq">Sin ingresar en el período</span><strong>{{ d.personas_sin_ingreso }}</strong></div>
          <div class="dato"><span class="etq">Dispositivos</span>
            <span class="lista">@for (x of d.por_dispositivo; track x.etiqueta) { <span>{{ x.etiqueta }}: <strong>{{ x.cantidad }}</strong></span> } @empty { — }</span>
          </div>
          <div class="dato"><span class="etq">Por dónde</span>
            <span class="lista">@for (x of d.por_canal; track x.etiqueta) { <span>{{ canal(x.etiqueta) }}: <strong>{{ x.cantidad }}</strong></span> } @empty { — }</span>
          </div>
        </div>

        <section class="panel" aria-labelledby="t-personas">
          <h2 id="t-personas">Por persona</h2>
          <label class="inline"><input type="checkbox" [ngModel]="soloSin()" (ngModelChange)="soloSin.set($event)" name="soloSin" /> Mostrar solo quienes no han ingresado</label>
          @if (!personas().length) {
            <app-empty-state titulo="Sin resultados" descripcion="Prueba con otro período o filtro." icono="users" />
          } @else {
            <div class="tabla-marco">
              <table class="tabla tabla-apilada">
                <caption class="sr-only">Ingresos por persona</caption>
                <thead><tr><th scope="col">Persona</th><th scope="col">Rol</th><th scope="col" class="num-col">Ingresos</th><th scope="col">Último ingreso</th><th scope="col">Por dónde</th><th scope="col">Dispositivo</th></tr></thead>
                <tbody>
                  @for (p of personas(); track p.id_usuario) {
                    <tr>
                      <th scope="row" class="nombre">{{ p.nombre }} <span class="ayuda">N.º {{ p.numero_estudiante }}</span></th>
                      <td data-etiqueta="Rol">{{ rol(p.rol) }}</td>
                      <td class="num" data-etiqueta="Ingresos">{{ p.ingresos }}</td>
                      <td data-etiqueta="Último ingreso">@if (p.ultimo) { {{ fecha(p.ultimo) }} } @else { <app-status-pill texto="Sin ingresos" tono="neutral" /> }</td>
                      <td data-etiqueta="Por dónde">{{ canal(p.canal) }}</td>
                      <td data-etiqueta="Dispositivo">{{ p.dispositivo ?? '—' }}</td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
        </section>

        <section class="panel" aria-labelledby="t-recientes">
          <h2 id="t-recientes">Ingresos recientes</h2>
          <p class="ayuda">Los últimos {{ d.recientes.length }} según los filtros. Hora de Chile.</p>
          @if (!d.recientes.length) {
            <app-empty-state titulo="Aún no hay ingresos" descripcion="Se empiezan a registrar desde que se activó esta función." icono="clock" />
          } @else {
            <div class="tabla-marco">
              <table class="tabla tabla-apilada">
                <caption class="sr-only">Ingresos recientes</caption>
                <thead><tr><th scope="col">Fecha y hora</th><th scope="col">Persona</th><th scope="col">Rol</th><th scope="col">Por dónde</th><th scope="col">Dispositivo</th></tr></thead>
                <tbody>
                  @for (r of d.recientes; track r.id) {
                    <tr>
                      <th scope="row" class="nombre">{{ fecha(r.fecha) }}</th>
                      <td data-etiqueta="Persona">{{ r.nombre }} <span class="ayuda">N.º {{ r.numero_estudiante }}</span></td>
                      <td data-etiqueta="Rol">{{ rol(r.rol) }}</td>
                      <td data-etiqueta="Por dónde">{{ canal(r.canal) }}</td>
                      <td data-etiqueta="Dispositivo">{{ r.dispositivo }}</td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
        </section>
      }
    </div>
  `,
  styles: `
    .filtros { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: var(--space-s); align-items: end; margin-bottom: var(--space-m); }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    label.inline { display: flex; align-items: center; gap: var(--space-2xs); }
    .resumen { display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: var(--space-s); margin-bottom: var(--space-m); }
    .dato { display: grid; gap: var(--space-3xs); align-content: start; padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .dato .etq { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .dato > strong { font-size: var(--step-2); }
    .lista { display: grid; gap: var(--space-3xs); font-size: 0.875rem; }
    .panel { display: grid; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .panel h2 { margin: 0; font-size: var(--step-1); }
    .ayuda { margin: 0; color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 400; }
    .nombre .ayuda, td .ayuda { display: block; }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .tabla th, .tabla td { vertical-align: middle; }
    .tabla th.num-col, .tabla td.num { text-align: right; font-variant-numeric: tabular-nums; }
  `,
})
export class AdminIngresosComponent implements OnInit {
  private readonly api = inject(AdminService);

  protected filtros: FiltrosIngresos = { dias: 30, canal: '', rol: '', q: '' };
  protected readonly datos = signal<IngresosAdmin | null>(null);
  protected readonly error = signal(false);
  protected readonly soloSin = signal(false);
  protected readonly personas = computed(() => {
    const todas = this.datos()?.personas ?? [];
    return this.soloSin() ? todas.filter(p => !p.ingresos) : todas;
  });

  protected readonly fecha = fechaHora;
  protected readonly canal = etiquetaCanal;
  protected readonly rol = etiquetaRol;

  ngOnInit(): void { this.cargar(); }

  protected cargar(): void {
    this.error.set(false);
    this.api.ingresos({ ...this.filtros, q: this.filtros.q.trim() }).subscribe({
      next: d => this.datos.set(d),
      error: () => this.error.set(true),
    });
  }
}
