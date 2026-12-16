import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { PruebaPapelResumen } from '../../../core/models/prueba-papel.model';
import { DocenteService } from '../../../core/services/docente.service';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

/** Lista de las pruebas en papel de la docente: desde aquí entra a subir las respuestas de cada una. */
@Component({
  selector: 'app-docente-pruebas-papel',
  imports: [RouterLink, DatePipe, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Pruebas en papel"
        subtitulo="Sube las respuestas de una prueba que tus estudiantes rindieron en papel y obtén sus resultados, el análisis del curso y las notas." />

      <section class="como" aria-labelledby="t-como">
        <h2 id="t-como">¿Cómo funciona?</h2>
        <ol>
          <li><strong>Elige la prueba</strong> de la lista de abajo.</li>
          <li><strong>Descarga la planilla</strong>: trae a tus estudiantes y una columna por pregunta.</li>
          <li><strong>Anota la letra</strong> que marcó cada estudiante (A, B, C o D) y guarda el archivo.</li>
          <li><strong>Súbelo, revísalo y confírmalo.</strong> Los resultados se calculan solos.</li>
        </ol>
      </section>

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar tus pruebas en papel." (reintentar)="cargar()" />
      } @else if (pruebas() === null) {
        <app-skeleton variante="row" [cantidad]="3" />
      } @else if (pruebas()!.length) {
        <div class="tabla-marco">
          <table class="tabla tabla-apilada">
            <caption class="sr-only">Pruebas en papel de tus cursos</caption>
            <thead><tr><th scope="col">Prueba</th><th scope="col">Curso</th><th scope="col">Fecha</th><th scope="col" class="num-col">Respuestas subidas</th><th scope="col">Estado</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (p of pruebas(); track p.id_sesion) {
                <tr>
                  <th scope="row" class="nombre" data-etiqueta="Prueba">{{ p.actividad }}</th>
                  <td data-etiqueta="Curso">{{ p.curso }}</td>
                  <td data-etiqueta="Fecha" class="num">{{ p.fecha | date: 'dd-MM-yyyy' }}</td>
                  <td data-etiqueta="Respuestas subidas" class="num-col num">{{ p.con_respuestas }} de {{ p.matriculados }}</td>
                  <td data-etiqueta="Estado">
                    @if (p.resultados_listos) { <app-status-pill texto="Resultados listos" tono="success" /> }
                    @else { <app-status-pill texto="Falta subir respuestas" tono="warning" /> }
                  </td>
                  <td data-etiqueta=""><a class="btn btn-primary btn-sm" [routerLink]="['/docente/papel', p.id_sesion]">{{ p.con_respuestas ? 'Abrir' : 'Subir respuestas' }}</a></td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      } @else {
        <app-empty-state titulo="Aún no tienes pruebas en papel"
          descripcion="Para que aparezca aquí, quien administra IAura debe crear una sala con el grupo «Papel» para tu curso y la actividad que usaste. Pídeselo y vuelve a esta página." icono="file-text" />
      }
    </div>
  `,
  styles: `
    .como { margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .como h2 { margin: 0 0 var(--space-2xs); font-size: var(--step-1); }
    .como ol { display: grid; gap: var(--space-3xs); margin: 0; padding-left: var(--space-m); color: var(--color-ink-muted); }
    .como strong { color: var(--color-ink); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
  `,
})
export class DocentePruebasPapelComponent {
  private readonly docente = inject(DocenteService);

  protected readonly pruebas = signal<PruebaPapelResumen[] | null>(null);
  protected readonly error = signal(false);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.docente.getPruebasPapel().subscribe({
      next: p => this.pruebas.set(p),
      error: () => this.error.set(true),
    });
  }
}
