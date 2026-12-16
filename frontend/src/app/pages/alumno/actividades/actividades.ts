import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { ActividadRealizada } from '../../../core/models/usuario.model';
import { AlumnoService } from '../../../core/services/alumno.service';
import { formatearPorcentaje } from '../../../shared/charts/logro';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

@Component({
  selector: 'app-alumno-actividades',
  imports: [RouterLink, DatePipe, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Mis actividades" subtitulo="Las actividades en que has participado. El resultado aparece cuando tu docente cierra la actividad." />

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar tus actividades." (reintentar)="cargar()" />
      } @else if (actividades() === null) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else if (actividades()!.length === 0) {
        <app-empty-state titulo="Aún no has hecho actividades" descripcion="Cuando juegues una actividad, aparecerá aquí con su resultado." icono="clipboard-list" />
      } @else {
        <div class="tabla-marco">
          <table class="tabla tabla-apilada">
            <caption class="sr-only">Tus actividades</caption>
            <thead><tr><th scope="col">Actividad</th><th scope="col">Fecha</th><th scope="col">Resultado</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (a of actividades(); track a.id_participacion) {
                <tr>
                  <th scope="row" class="nombre" data-etiqueta="Actividad">{{ a.nombre_actividad }}</th>
                  <td data-etiqueta="Fecha" class="num">{{ a.fecha_inicio | date: 'dd-MM-yyyy' }}</td>
                  <td data-etiqueta="Resultado">
                    @if (a.resultados_disponibles && a.porcentaje_logro !== null && a.porcentaje_logro !== undefined) {
                      <app-status-pill [texto]="fmt(a.porcentaje_logro) + ' · ' + nivel(a.nivel_logro).texto" [tono]="nivel(a.nivel_logro).tono" />
                    } @else if (a.enviada === false) {
                      <app-status-pill [texto]="a.sesion_cerrada ? 'No la enviaste' : 'Aún no la envías'" [tono]="a.sesion_cerrada ? 'neutral' : 'warning'" />
                    } @else {
                      <app-status-pill texto="Enviada" tono="primary" />
                      <span class="tenue">Tu resultado estará cuando tu docente cierre la actividad.</span>
                    }
                  </td>
                  <td data-etiqueta="">
                    @if (a.resultados_disponibles) { <a class="btn btn-ghost btn-sm" [routerLink]="['/alumno/actividades', a.id_participacion]">Ver resultados</a> }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      }
    </div>
  `,
  styles: `
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .tenue { display: block; margin-top: var(--space-3xs); color: var(--color-ink-muted); font-size: 0.8125rem; }
  `,
})
export class AlumnoActividadesComponent {
  private readonly alumno = inject(AlumnoService);
  protected readonly actividades = signal<ActividadRealizada[] | null>(null);
  protected readonly error = signal(false);

  protected readonly fmt = formatearPorcentaje;
  protected nivel = (valor: string | null | undefined) => etiquetar('nivel', valor);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.alumno.getActividades().subscribe({
      next: a => this.actividades.set(a),
      error: () => this.error.set(true),
    });
  }
}
