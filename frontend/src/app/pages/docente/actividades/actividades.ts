import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { forkJoin, of, switchMap } from 'rxjs';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { SesionResumenDocente } from '../../../core/models/analitica.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { DocenteService } from '../../../core/services/docente.service';
import { formatearPorcentaje } from '../../../shared/charts/logro';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

@Component({
  selector: 'app-docente-actividades',
  imports: [FormsModule, RouterLink, DatePipe, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Actividades" subtitulo="Todas las actividades de tus cursos, de la más reciente a la más antigua." />

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar las actividades de tus cursos." (reintentar)="cargar()" />
      } @else if (sesiones() === null) {
        <app-skeleton variante="row" [cantidad]="6" />
      } @else {
        <div class="filtros">
          <label>Buscar<input class="field" type="search" [ngModel]="buscar()" (ngModelChange)="buscar.set($event)" placeholder="Nombre de la actividad" /></label>
          <label>Curso
            <select class="field" [ngModel]="curso()" (ngModelChange)="curso.set($event)">
              <option value="">Todos los cursos</option>
              @for (c of cursos(); track c) { <option [value]="c">{{ c }}</option> }
            </select>
          </label>
          <label>Estado
            <select class="field" [ngModel]="estado()" (ngModelChange)="estado.set($event)">
              <option value="">Todos</option><option value="Programada">Programada</option><option value="En_Curso">En curso</option><option value="Calculando">Procesando resultados</option><option value="Cerrada">Cerradas</option>
            </select>
          </label>
        </div>

        @if (filtradas().length) {
          <div class="tabla-marco">
            <table class="tabla tabla-apilada">
              <caption class="sr-only">Actividades de tus cursos</caption>
              <thead><tr><th scope="col">Actividad</th><th scope="col">Curso</th><th scope="col">Fecha</th><th scope="col">Estado</th><th scope="col" class="num-col">Participaron</th><th scope="col" class="num-col">Logro promedio</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
              <tbody>
                @for (s of filtradas(); track s.id_sesion) {
                  <tr>
                    <th scope="row" class="nombre" data-etiqueta="Actividad">{{ s.nombre_actividad }}<span class="sala">Sala {{ s.codigo_sesion }}</span></th>
                    <td data-etiqueta="Curso">{{ s.nombre_curso }}</td>
                    <td data-etiqueta="Fecha" class="num">{{ s.fecha_inicio | date: 'dd-MM-yyyy' }}</td>
                    <td data-etiqueta="Estado"><app-status-pill [texto]="etiqueta(s.estado_sesion).texto" [tono]="etiqueta(s.estado_sesion).tono" /></td>
                    <td data-etiqueta="Participaron" class="num-col num">{{ s.total_ingresaron }} de {{ s.total_matriculados }}</td>
                    <td data-etiqueta="Logro promedio" class="num-col num">{{ s.promedio_logro_si === null ? '—' : fmt(s.promedio_logro_si) }}</td>
                    <td data-etiqueta=""><a class="btn btn-ghost btn-sm" [routerLink]="['/docente/sesiones', s.id_sesion]">{{ s.estado_sesion === 'Cerrada' ? 'Ver resultados' : 'Abrir' }}</a></td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        } @else {
          <app-empty-state [titulo]="sesiones()!.length ? 'No hay actividades con estos filtros' : 'Aún no hay actividades'"
            [descripcion]="sesiones()!.length ? 'Prueba con otro curso o estado.' : 'Cuando se cree una actividad para tus cursos aparecerá aquí.'" icono="clipboard-list">
            @if (sesiones()!.length) { <button type="button" class="btn btn-secondary" (click)="limpiar()">Quitar filtros</button> }
          </app-empty-state>
        }
      }
    </div>
  `,
  styles: `
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .sala { display: block; color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 400; }
  `,
})
export class DocenteActividadesComponent {
  private readonly docente = inject(DocenteService);
  private readonly api = inject(AnaliticaService);

  protected readonly sesiones = signal<SesionResumenDocente[] | null>(null);
  protected readonly error = signal(false);
  protected readonly buscar = signal('');
  protected readonly curso = signal('');
  protected readonly estado = signal('');

  protected readonly cursos = computed(() => [...new Set((this.sesiones() ?? []).map(s => s.nombre_curso))].sort((a, b) => a.localeCompare(b, 'es')));
  protected readonly filtradas = computed(() => {
    const texto = this.buscar().toLocaleLowerCase('es');
    return (this.sesiones() ?? []).filter(s =>
      (!this.curso() || s.nombre_curso === this.curso()) && (!this.estado() || s.estado_sesion === this.estado()) &&
      s.nombre_actividad.toLocaleLowerCase('es').includes(texto));
  });

  protected readonly fmt = formatearPorcentaje;
  protected etiqueta = (valor: string) => etiquetar('sesion', valor);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.docente.getCursos().pipe(
      switchMap(cursos => cursos.length
        ? forkJoin(cursos.map(c => this.api.getSesionesCurso(c.id_curso_anio)))
        : of([] as SesionResumenDocente[][])),
    ).subscribe({
      next: grupos => this.sesiones.set(grupos.flat().sort((a, b) =>
        (b.fecha_inicio ? Date.parse(b.fecha_inicio) : 0) - (a.fecha_inicio ? Date.parse(a.fecha_inicio) : 0))),
      error: () => this.error.set(true),
    });
  }

  protected limpiar(): void {
    this.buscar.set('');
    this.curso.set('');
    this.estado.set('');
  }
}
