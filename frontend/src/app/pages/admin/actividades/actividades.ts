import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ActividadFilaAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

/** Lista de actividades (conjuntos de preguntas que se juegan en una sala). */
@Component({
  selector: 'app-admin-actividades',
  imports: [RouterLink, PageHeaderComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Actividades" subtitulo="Una actividad es un conjunto ordenado de preguntas. Se juega en una sala.">
        <a acciones class="btn btn-primary" routerLink="/admin/actividades/nueva">Nueva actividad</a>
      </app-page-header>

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar las actividades." (reintentar)="cargar()" />
      } @else if (actividades() === null) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else if (!actividades()!.length) {
        <app-empty-state titulo="Aún no hay actividades" descripcion="Crea la primera con «Nueva actividad»." icono="clipboard-list" />
      } @else {
        <div class="tabla-marco">
          <table class="tabla">
            <caption class="sr-only">Actividades</caption>
            <thead><tr><th scope="col">Nombre</th><th scope="col">Preguntas</th><th scope="col">Salas</th><th scope="col">Partidas</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (a of actividades(); track a.id_actividad) {
                <tr>
                  <th scope="row" class="nombre">{{ a.nombre }}</th>
                  <td class="num">{{ a.n_preguntas }}</td>
                  <td class="num">{{ a.n_salas }}</td>
                  <td class="num">{{ a.n_participaciones }}</td>
                  <td><a class="btn btn-ghost btn-sm" [routerLink]="['/admin/actividades', a.id_actividad]">Abrir</a></td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      }
    </div>
  `,
  styles: `.nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }`,
})
export class AdminActividadesComponent {
  private readonly api = inject(AdminService);
  protected readonly actividades = signal<ActividadFilaAdmin[] | null>(null);
  protected readonly error = signal(false);

  constructor() { this.cargar(); }

  protected cargar(): void {
    this.error.set(false);
    this.api.actividades().subscribe({ next: a => this.actividades.set(a), error: () => this.error.set(true) });
  }
}
