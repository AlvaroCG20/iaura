import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { etiquetar } from '../../../../core/i18n/etiquetas';
import { PrioridadRevision } from '../../../../core/models/exploracion.model';
import { formatearDuracion } from '../../../../core/utils/duracion';
import { formatearPorcentaje } from '../../../../shared/charts/logro';
import { CardComponent } from '../../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../../shared/ui/error-state/error-state';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../../shared/ui/status-pill/status-pill';
import { ActividadResultadosStore } from '../actividad-resultados.store';

type Prioridad = PrioridadRevision | 'no_ingreso';

interface Fila {
  idUsuario: number;
  nombre: string;
  participo: boolean;
  logro: number | null;
  /** Segundos que registró el juego (pista; no interviene en la prioridad). */
  tiempo: number | null;
  prioridad: Prioridad;
  nOas: number;
  oas: number[];
  dificultades: { id_oa: number; codigo: string; eje: string | null }[];
}

const ORDEN: Record<Prioridad, number> = { alta: 0, media: 1, sin_entrega: 2, sin_prioridad: 3, no_ingreso: 4 };

/** Qué estudiantes conviene revisar primero. Regla visible, solo con resultados académicos. */
@Component({
  selector: 'app-resultados-estudiantes',
  imports: [FormsModule, RouterLink, CardComponent, StatusPillComponent, EmptyStateComponent, ErrorStateComponent, SkeletonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <app-card titulo="Estudiantes que requieren atención"
      descripcion="Ordenados por prioridad de revisión. Es una guía para decidir apoyos, no una calificación."
      explicacion="Solo depende del logro general de la actividad. Prioridad alta: menos de 50 %. Necesita refuerzo: de 50 % a menos de 75 %. Desempeño satisfactorio: 75 % o más. Los objetivos por reforzar y el tiempo se muestran aparte y no cambian la prioridad. El tiempo lo registró el juego (se puede explorar libremente): es solo una pista, no mide esfuerzo.">
      <p class="nota-metodo">Regla actual: un objetivo cuenta como «por reforzar» cuando su logro es menor a {{ store.umbral() }} %.</p>

      <div class="filtros">
        <label>Buscar
          <input class="field" type="search" [ngModel]="buscar()" (ngModelChange)="buscar.set($event)" placeholder="Nombre del estudiante" />
        </label>
        <label>Prioridad
          <select class="field" [ngModel]="prioridad()" (ngModelChange)="prioridad.set($event)">
            <option value="">Todas</option>
            <option value="alta">Prioridad de revisión alta</option>
            <option value="media">Necesita refuerzo</option>
            <option value="sin_entrega">Sin entrega final</option>
            <option value="sin_prioridad">Desempeño satisfactorio</option>
          </select>
        </label>
        <label>Objetivo
          <select class="field" [ngModel]="oa()" (ngModelChange)="oa.set($event)">
            <option value="">Todos los objetivos</option>
            @for (o of store.exploracion()?.oas ?? []; track o.id_oa) { <option [value]="o.id_oa">{{ o.codigo }} · {{ o.eje }}</option> }
          </select>
        </label>
        <label>Por reforzar bajo
          <select class="field" [ngModel]="store.umbral()" (ngModelChange)="store.cambiarUmbral(+$event)">
            <option [ngValue]="25">25 %</option><option [ngValue]="50">50 %</option><option [ngValue]="75">75 %</option>
          </select>
        </label>
      </div>

      @if (store.exploracionConError()) {
        <app-error-state mensaje="No pudimos calcular la prioridad de revisión." (reintentar)="store.cargarExploracion()" />
      } @else if (!store.exploracion()) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else if (filas().length) {
        <div class="tabla-marco">
          <table class="tabla tabla-apilada">
            <caption class="sr-only">Estudiantes con su logro, objetivos por reforzar y prioridad de revisión</caption>
            <thead><tr><th scope="col">Estudiante</th><th scope="col">Logro</th><th scope="col" class="num-col">Tiempo</th><th scope="col" class="num-col">Objetivos por reforzar</th><th scope="col">Principales dificultades</th><th scope="col">Prioridad</th></tr></thead>
            <tbody>
              @for (f of filas(); track f.idUsuario) {
                <tr>
                  <th scope="row" data-etiqueta="Estudiante" class="nombre">
                    @if (f.participo) { <a [routerLink]="['/docente/sesiones', store.idSesion(), 'alumnos', f.idUsuario]">{{ f.nombre }}</a> } @else { {{ f.nombre }} }
                  </th>
                  <td data-etiqueta="Logro" class="num">{{ f.logro === null ? '—' : fmt(f.logro) }}</td>
                  <td data-etiqueta="Tiempo" class="num-col num">{{ f.participo ? duracion(f.tiempo) : '—' }}</td>
                  <td data-etiqueta="Objetivos por reforzar" class="num-col num">{{ f.participo ? f.nOas : '—' }}</td>
                  <td data-etiqueta="Principales dificultades">
                    <span class="chips">
                      @for (d of f.dificultades; track d.id_oa) { <span class="chip" [title]="d.eje ?? ''">{{ d.codigo }}</span> } @empty { <span class="tenue">—</span> }
                    </span>
                  </td>
                  <td data-etiqueta="Prioridad"><app-status-pill [texto]="pill(f.prioridad).texto" [tono]="pill(f.prioridad).tono" /></td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      } @else {
        <app-empty-state titulo="No hay estudiantes con estos filtros" descripcion="Prueba con otra prioridad u objetivo." icono="search">
          <button type="button" class="btn btn-secondary" (click)="limpiar()">Quitar filtros</button>
        </app-empty-state>
      }
    </app-card>
  `,
  styles: `
    .nombre { text-align: left; font-weight: 600; text-transform: none; letter-spacing: 0; font-size: 0.9375rem; color: var(--color-ink); white-space: normal; }
    .chips { display: inline-flex; flex-wrap: wrap; gap: var(--space-3xs); }
    .tenue { color: var(--color-ink-muted); }
  `,
})
export class EstudiantesResultadosComponent {
  protected readonly store = inject(ActividadResultadosStore);
  protected readonly buscar = signal('');
  protected readonly prioridad = signal('');
  protected readonly oa = signal('');
  protected readonly fmt = formatearPorcentaje;
  protected readonly duracion = formatearDuracion;

  protected readonly filas = computed<Fila[]>(() => {
    const exploracion = this.store.exploracion();
    if (!exploracion) return [];
    const participantes = new Map(exploracion.estudiantes.map(e => [e.id_usuario, e]));
    const tiempos = new Map(this.store.alumnos().map(a => [a.id_usuario, a.tiempo_total_segundos]));
    const filas: Fila[] = exploracion.estudiantes.map(e => ({
      idUsuario: e.id_usuario, nombre: e.nombre, participo: true, logro: e.logro, tiempo: tiempos.get(e.id_usuario) ?? null, prioridad: e.prioridad,
      nOas: e.n_oas_por_reforzar, oas: e.oas_por_reforzar, dificultades: e.principales_dificultades,
    }));
    // Quien no envió la actividad se trata igual que quien nunca entró: sin información no se le atribuye desempeño.
    if (this.store.incluirNoFinalizados()) {
      for (const a of this.store.alumnos()) {
        if (!participantes.has(a.id_usuario)) {
          filas.push({ idUsuario: a.id_usuario, nombre: a.nombre_usuario, participo: false, logro: null, tiempo: null,
            prioridad: 'no_ingreso', nOas: 0, oas: [], dificultades: [] });
        }
      }
    }
    const texto = this.buscar().toLocaleLowerCase('es');
    const prioridad = this.prioridad();
    const oa = Number(this.oa());
    return filas
      .filter(f => (!texto || f.nombre.toLocaleLowerCase('es').includes(texto)) &&
        (!prioridad || f.prioridad === prioridad) && (!oa || f.oas.includes(oa)))
      .sort((a, b) => ORDEN[a.prioridad] - ORDEN[b.prioridad] || (a.logro ?? 0) - (b.logro ?? 0) || a.nombre.localeCompare(b.nombre, 'es'));
  });

  protected pill(p: Prioridad) {
    return p === 'no_ingreso' ? { texto: 'No ingresó', tono: 'neutral' as const } : etiquetar('prioridad', p);
  }

  protected limpiar(): void {
    this.buscar.set('');
    this.prioridad.set('');
    this.oa.set('');
  }
}
