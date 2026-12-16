import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ResumenAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatTileComponent } from '../../../shared/ui/stat-tile/stat-tile';

/** Inicio del panel de administración: cifras generales de la plataforma. */
@Component({
  selector: 'app-admin-inicio',
  imports: [RouterLink, PageHeaderComponent, StatTileComponent, SkeletonComponent, ErrorStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Administración" subtitulo="Desde aquí puedes preparar y arreglar todo lo de la plataforma sin usar la consola del servidor." />
      @if (error()) {
        <app-error-state mensaje="No pudimos cargar el resumen." (reintentar)="cargar()" />
      } @else if (resumen(); as r) {
        <div class="tiles">
          <app-stat-tile etiqueta="Estudiantes activos" [valor]="r.estudiantes" icono="users" />
          <app-stat-tile etiqueta="Docentes activos" [valor]="r.docentes" icono="graduation-cap" />
          <app-stat-tile etiqueta="Cuentas desactivadas" [valor]="r.inactivos" icono="lock" tono="neutral" />
          <app-stat-tile etiqueta="Cursos" [valor]="r.cursos" icono="book-open" />
          <app-stat-tile etiqueta="Preguntas" [valor]="r.preguntas" icono="list-checks" />
          <app-stat-tile etiqueta="Actividades" [valor]="r.actividades" icono="clipboard-list" />
          <app-stat-tile etiqueta="Salas abiertas ahora" [valor]="r.sesiones_activas" [detalle]="'de ' + r.sesiones_total + ' en total'" icono="play" tono="success" />
        </div>
      } @else {
        <app-skeleton variante="tile" [cantidad]="4" />
      }

      <section class="guia" aria-labelledby="guia-t">
        <h2 id="guia-t">Preparar una actividad nueva</h2>
        <ol>
          <li><a routerLink="/admin/usuarios">Crea o importa a los estudiantes</a> y <a routerLink="/admin/cursos">matricúlalos en su curso</a>.</li>
          <li><a routerLink="/admin/preguntas">Crea las preguntas</a> (con su paso a paso y las notas de error).</li>
          <li><a routerLink="/admin/actividades">Arma la actividad</a> con las preguntas en orden.</li>
          <li>Si es del grupo G3, <a routerLink="/admin/intereses">carga los intereses</a> de cada estudiante.</li>
          <li><a routerLink="/admin/salas">Abre la sala</a>: elige curso, grupo y horario, y entrega el código.</li>
          <li>Si es G3, genera y aprueba las plantillas en Contextualización (desde la sala).</li>
          <li>Al terminar, cierra la sala para calcular los resultados.</li>
        </ol>
      </section>
    </div>
  `,
  styles: `
    .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: var(--space-s); }
    .guia { margin-top: var(--space-l); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .guia h2 { margin: 0 0 var(--space-xs); font-size: var(--step-1); }
    .guia ol { margin: 0; padding-left: var(--space-m); display: grid; gap: var(--space-2xs); }
  `,
})
export class AdminInicioComponent {
  private readonly api = inject(AdminService);
  protected readonly resumen = signal<ResumenAdmin | null>(null);
  protected readonly error = signal(false);

  constructor() { this.cargar(); }

  protected cargar(): void {
    this.error.set(false);
    this.api.resumen().subscribe({
      next: r => this.resumen.set(r),
      error: () => this.error.set(true),
    });
  }
}
