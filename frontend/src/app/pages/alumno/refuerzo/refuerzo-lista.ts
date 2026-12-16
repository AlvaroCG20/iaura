import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { EstadoRefuerzo, HistorialRefuerzo, RefuerzoResumen } from '../../../core/models/refuerzo.model';
import { RefuerzoService } from '../../../core/services/refuerzo.service';
import { formatearPorcentaje } from '../../../shared/charts/logro';
import { CardComponent } from '../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

const ACCION: Record<EstadoRefuerzo, string | null> = {
  generando: 'Ver estado', lista: 'Comenzar', en_curso: 'Continuar', finalizada: 'Ver resultados', error: null,
};

/** Historial de las actividades de refuerzo del estudiante y cuántas le quedan. */
@Component({
  selector: 'app-refuerzo-lista',
  imports: [RouterLink, DatePipe, CardComponent, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent,
    EmptyStateComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Refuerzo"
        subtitulo="Practica con ejercicios nuevos sobre lo que más necesitas. La IA los crea solo cuando tú lo pides." />

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar tus actividades de refuerzo." (reintentar)="cargar()" />
      } @else if (historial(); as h) {
        <app-card>
          <div class="cupo">
            <div>
              <p class="cupo-titulo"><strong>Te {{ h.cupo_restante === 1 ? 'queda' : 'quedan' }} {{ h.cupo_restante }} de {{ h.cupo_total }} actividades de refuerzo.</strong></p>
              <p class="tenue">Son un apoyo opcional: no cambian tus resultados ni se muestran como una evaluación. Una vez creadas no se pueden borrar.</p>
            </div>
            @if (h.cupo_restante > 0) {
              <a class="btn btn-primary" routerLink="/alumno/refuerzo/nuevo"><app-icon name="sparkles" [size]="18" /> Crear actividad de refuerzo</a>
            } @else {
              <span class="agotado" role="status">Ya usaste todas tus actividades de refuerzo.</span>
            }
          </div>
        </app-card>

        @if (h.items.length === 0) {
          <app-empty-state titulo="Aún no has creado actividades de refuerzo"
            descripcion="Entra a los resultados de una de tus actividades y elige «Crear actividad de refuerzo» para practicar con ejercicios nuevos." icono="dumbbell">
            <a class="btn btn-secondary" routerLink="/alumno/actividades">Ir a mis actividades</a>
          </app-empty-state>
        } @else {
          <div class="tabla-marco">
            <table class="tabla tabla-apilada">
              <caption class="sr-only">Tus actividades de refuerzo</caption>
              <thead><tr><th scope="col">Actividad</th><th scope="col">Creada</th><th scope="col">Modalidad</th><th scope="col">Estado</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
              <tbody>
                @for (r of h.items; track r.id) {
                  <tr>
                    <th scope="row" class="nombre" data-etiqueta="Actividad">{{ r.nombre }}</th>
                    <td data-etiqueta="Creada" class="num">{{ r.creada_en | date: 'dd-MM-yyyy' }}</td>
                    <td data-etiqueta="Modalidad"><app-status-pill [texto]="modalidad(r).texto" [tono]="modalidad(r).tono" /></td>
                    <td data-etiqueta="Estado">
                      <app-status-pill [texto]="estado(r).texto" [tono]="estado(r).tono" />
                      @if (r.estado === 'finalizada' && r.puntaje !== null) { <span class="resultado num">{{ r.puntaje }} de {{ r.total }} · {{ fmt(porcentaje(r)) }}</span> }
                    </td>
                    <td data-etiqueta="">
                      @if (accion(r); as texto) { <a class="btn btn-ghost btn-sm" [routerLink]="['/alumno/refuerzo', r.id]">{{ texto }}</a> }
                      @else { <span class="tenue">No cuenta para tu límite</span> }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
      } @else {
        <app-skeleton variante="row" [cantidad]="4" />
      }
    </div>
  `,
  styles: `
    .cupo { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--space-s); }
    .cupo p { margin: 0; }
    .cupo-titulo { font-size: var(--step-1); }
    .tenue { color: var(--color-ink-muted); font-size: 0.9375rem; }
    .agotado { color: var(--color-warning-ink); font-weight: 600; }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .resultado { margin-left: var(--space-2xs); color: var(--color-ink-muted); font-size: 0.875rem; }
  `,
})
export class RefuerzoListaComponent {
  private readonly api = inject(RefuerzoService);
  private readonly destroyRef = inject(DestroyRef);
  private temporizador: ReturnType<typeof setTimeout> | null = null;

  protected readonly historial = signal<HistorialRefuerzo | null>(null);
  protected readonly error = signal(false);
  protected readonly fmt = formatearPorcentaje;
  protected readonly estado = (r: RefuerzoResumen) => etiquetar('refuerzo', r.estado);
  protected readonly modalidad = (r: RefuerzoResumen) => etiquetar('modalidadRefuerzo', r.modalidad);
  protected readonly accion = (r: RefuerzoResumen) => ACCION[r.estado];
  protected readonly porcentaje = (r: RefuerzoResumen) => (r.total ? (100 * (r.puntaje ?? 0)) / r.total : 0);
  protected readonly hayGenerando = computed(() => this.historial()?.items.some(i => i.estado === 'generando') ?? false);

  constructor() {
    this.cargar();
    this.destroyRef.onDestroy(() => this.temporizador && clearTimeout(this.temporizador));
  }

  protected cargar(): void {
    this.error.set(false);
    this.api.historial().subscribe({
      next: h => {
        this.historial.set(h);
        // Si alguna se está creando, se vuelve a mirar sola hasta que termine.
        if (this.hayGenerando()) this.temporizador = setTimeout(() => this.cargar(), 4000);
      },
      error: () => this.error.set(true),
    });
  }
}
