import { ChangeDetectionStrategy, Component, computed, effect, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { EstadoRespuestaOA, ObjetivoExplorable } from '../../../../core/models/exploracion.model';
import { BarItem, BarListComponent } from '../../../../shared/charts/bar-list/bar-list';
import { formatearPorcentaje, tonoPorLogro } from '../../../../shared/charts/logro';
import { MathTextComponent } from '../../../../shared/components/math-text/math-text';
import { CardComponent } from '../../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../../shared/ui/icon/icon';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../../shared/ui/status-pill/status-pill';
import { ActividadResultadosStore } from '../actividad-resultados.store';

type Orden = 'logro' | 'codigo' | 'apoyo';
type EstudianteOA = ObjetivoExplorable['estudiantes'][number];
type PreguntaOA = ObjetivoExplorable['preguntas'][number];

/** Nivel 2: dónde están las dificultades. Logro por eje y por objetivo de aprendizaje, con su evidencia. */
@Component({
  selector: 'app-resultados-objetivos',
  imports: [FormsModule, RouterLink, CardComponent, BarListComponent, StatusPillComponent, MathTextComponent,
    EmptyStateComponent, ErrorStateComponent, SkeletonComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (store.curso(); as c) {
      <app-card titulo="Logro por eje temático" descripcion="De menor a mayor logro. Elige un eje para ver sus objetivos."
        explicacion="Promedio del porcentaje de logro de los estudiantes considerados en las preguntas de cada eje.">
        <app-bar-list [items]="ejes()" etiqueta="Logro por eje temático" [seleccionable]="true" (seleccionar)="elegirEje($event.etiqueta)" />
      </app-card>
    }

    <app-card titulo="Objetivos de aprendizaje" descripcion="Abre un objetivo para ver sus preguntas y qué le pasó a cada estudiante por reforzar."
      explicacion="Logro del objetivo: promedio del logro de los estudiantes en las preguntas asociadas. Un resultado bajo indica dónde reforzar, pero no prueba por sí solo dominio o falta de dominio.">
      <div class="filtros">
        <label>Buscar
          <input class="field" type="search" [ngModel]="buscar()" (ngModelChange)="buscar.set($event)" placeholder="Código o contenido" />
        </label>
        <label>Eje
          <select class="field" [ngModel]="eje()" (ngModelChange)="eje.set($event)">
            <option value="">Todos los ejes</option>
            @for (e of nombresEjes(); track e) { <option [value]="e">{{ e }}</option> }
          </select>
        </label>
        <label>Ordenar por
          <select class="field" [ngModel]="orden()" (ngModelChange)="orden.set($event)">
            <option value="logro">Menor logro primero</option>
            <option value="apoyo">Más estudiantes por reforzar</option>
            <option value="codigo">Código del objetivo</option>
          </select>
        </label>
        <label>Se considera por reforzar bajo
          <select class="field" [ngModel]="store.umbral()" (ngModelChange)="store.cambiarUmbral(+$event)">
            <option [ngValue]="25">25 %</option><option [ngValue]="50">50 %</option><option [ngValue]="75">75 %</option>
          </select>
        </label>
      </div>

      @if (store.exploracionConError()) {
        <app-error-state mensaje="No pudimos calcular los objetivos de aprendizaje." (reintentar)="store.cargarExploracion()" />
      } @else if (!store.exploracion()) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else {
        <p class="conteo" aria-live="polite">{{ filas().length }} {{ filas().length === 1 ? 'objetivo' : 'objetivos' }}</p>
        @if (filas().length) {
          <ul class="objetivos">
            @for (o of filas(); track o.id_oa) {
              <li class="objetivo" [class.abierto]="abierto(o.id_oa)">
                <button type="button" class="cabecera" [attr.aria-expanded]="abierto(o.id_oa)" [attr.aria-controls]="'oa-' + o.id_oa" (click)="alternar(o.id_oa)">
                  <app-icon class="flecha" [name]="abierto(o.id_oa) ? 'chevron-down' : 'chevron-right'" [size]="18" />
                  <span class="principal">
                    <span class="titulo"><strong>{{ o.codigo }}</strong><span class="chip">{{ o.eje }}</span>@if (o.nivel) { <span class="chip">{{ o.nivel }}</span> }</span>
                    <span class="desc">{{ o.descripcion }}</span>
                    <span class="evidencia">{{ o.n_correctas }} de {{ o.n_oportunidades }} aciertos · {{ o.n_preguntas }} {{ o.n_preguntas === 1 ? 'pregunta' : 'preguntas' }} · {{ o.n_estudiantes }} {{ o.n_estudiantes === 1 ? 'estudiante' : 'estudiantes' }}</span>
                  </span>
                  <span class="cifras">
                    @if (o.logro !== null) { <app-status-pill [texto]="fmt(o.logro)" [tono]="tono(o.logro)" /> } @else { <span class="tenue">Sin evidencia</span> }
                    <span class="reforzar" [class.hay]="o.estudiantes.length > 0"><strong class="num">{{ o.estudiantes.length }}</strong> por reforzar</span>
                  </span>
                </button>

                @if (abierto(o.id_oa)) {
                  <div class="detalle" [id]="'oa-' + o.id_oa">
                    <section aria-label="Preguntas del objetivo">
                      <h3>Preguntas de este objetivo</h3>
                      <ol class="preguntas">
                        @for (p of o.preguntas; track p.id_pregunta) {
                          <li>
                            <span class="num-p">P{{ p.numero }}</span>
                            <div class="enunciado"><app-math-text [text]="p.enunciado" /></div>
                            <div class="acierto">
                              @if (p.tasa_acierto != null) {
                                <span class="valor num" [class]="'valor num ' + tono(p.tasa_acierto)">{{ fmt(p.tasa_acierto) }}</span>
                                <span class="barra" aria-hidden="true"><span [class]="tono(p.tasa_acierto)" [style.width.%]="p.tasa_acierto"></span></span>
                                <span class="tenue">de acierto en el curso</span>
                              }
                              @if (p.id_pregunta === masDificil(o)) { <span class="chip alerta">La de menor acierto</span> }
                            </div>
                            <a class="ver" routerLink="../preguntas" [queryParams]="{ pregunta: p.id_pregunta }">Analizar <span class="sr-only">la pregunta {{ p.numero }}</span> <app-icon name="arrow-right" [size]="14" /></a>
                          </li>
                        }
                      </ol>
                    </section>

                    <section aria-label="Estudiantes por reforzar">
                      <h3>Estudiantes por reforzar <span class="tenue">({{ o.estudiantes.length }})</span></h3>
                      @if (o.estudiantes.length) {
                        <p class="ayuda">Ordenados de menor a mayor logro en este objetivo. Cada columna es una pregunta del objetivo.</p>
                        <div class="marco">
                          <table class="matriz">
                            <caption class="sr-only">Resultado de cada estudiante por reforzar en las preguntas del objetivo {{ o.codigo }}</caption>
                            <thead>
                              <tr>
                                <th scope="col" class="nombre">Estudiante</th>
                                @for (p of o.preguntas; track p.id_pregunta) {
                                  <th scope="col" class="cel"><a routerLink="../preguntas" [queryParams]="{ pregunta: p.id_pregunta }" [title]="'Analizar la pregunta ' + p.numero">P{{ p.numero }}</a></th>
                                }
                                <th scope="col" class="cel">Aciertos</th>
                              </tr>
                            </thead>
                            <tbody>
                              @for (s of ordenados(o); track s.id_usuario) {
                                <tr>
                                  <th scope="row" class="nombre">
                                    @if (s.finalizo) { <a [routerLink]="['/docente/sesiones', store.idSesion(), 'alumnos', s.id_usuario]">{{ s.nombre }}</a> } @else { {{ s.nombre }} <span class="chip">Sin entrega final</span> }
                                  </th>
                                  @for (p of o.preguntas; track p.id_pregunta) {
                                    @let estado = estadoDe(s, p);
                                    <td class="cel" [class]="'cel ' + estado" [title]="ROTULO[estado]">
                                      @switch (estado) {
                                        @case ('correcta') { <app-icon name="check" [size]="16" /> }
                                        @case ('incorrecta') { <app-icon name="x" [size]="16" /> }
                                        @case ('sin_responder') { <span aria-hidden="true">—</span> }
                                        @default { <span aria-hidden="true">○</span> }
                                      }
                                      <span class="sr-only">{{ ROTULO[estado] }}</span>
                                    </td>
                                  }
                                  <td class="cel num total"><strong>{{ s.correctas }}</strong> de {{ s.preguntas }}</td>
                                </tr>
                              }
                            </tbody>
                          </table>
                        </div>
                        <ul class="leyenda" aria-label="Significado de los símbolos">
                          <li><span class="marca correcta"><app-icon name="check" [size]="14" /></span> Acertó</li>
                          <li><span class="marca incorrecta"><app-icon name="x" [size]="14" /></span> Se equivocó</li>
                          <li><span class="marca sin_responder" aria-hidden="true">—</span> La vio y no respondió</li>
                          <li><span class="marca no_vista" aria-hidden="true">○</span> No la encontró</li>
                        </ul>
                      } @else {
                        <p class="vacio"><app-icon name="circle-check" [size]="16" /> Ningún estudiante quedó bajo el {{ store.umbral() }} % en este objetivo.</p>
                      }
                    </section>
                  </div>
                }
              </li>
            }
          </ul>
        } @else {
          <app-empty-state titulo="No hay objetivos con estos filtros" descripcion="Prueba con otro eje o borra la búsqueda." icono="search">
            <button type="button" class="btn btn-secondary" (click)="limpiar()">Mostrar todos los objetivos</button>
          </app-empty-state>
        }
      }
    </app-card>
  `,
  styles: `
    :host { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-m); }
    .conteo { margin: 0 0 var(--space-2xs); color: var(--color-ink-muted); font-size: var(--step--1); }
    .tenue { color: var(--color-ink-muted); }

    .objetivos { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    .objetivo { min-width: 0; border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); overflow: hidden; }
    .objetivo.abierto { border-color: var(--color-primary); }
    .cabecera { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: start; gap: var(--space-s); width: 100%; padding: var(--space-s) var(--space-m); border: 0; background: transparent; color: var(--color-ink); text-align: left; }
    .cabecera:hover { background: var(--color-surface-muted); }
    .flecha { margin-top: 0.2rem; color: var(--color-ink-muted); }
    .principal { display: grid; gap: var(--space-2xs); min-width: 0; }
    .titulo { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); }
    .titulo strong { font-size: var(--step-1); }
    .cabecera:hover .titulo strong { color: var(--color-primary); }
    .desc { max-width: 70ch; color: var(--color-ink); line-height: 1.45; }
    .evidencia { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .cifras { display: grid; justify-items: end; gap: var(--space-2xs); }
    .reforzar { color: var(--color-ink-muted); font-size: 0.8125rem; white-space: nowrap; }
    .reforzar.hay { color: var(--color-warning-ink); font-weight: 600; }

    .detalle { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-m); padding: var(--space-m); border-top: 1px solid var(--color-border); background: var(--color-surface-muted); }
    .detalle section { min-width: 0; }
    .detalle h3 { margin: 0 0 var(--space-2xs); font-size: var(--step-0); }
    .ayuda { margin: 0 0 var(--space-xs); color: var(--color-ink-muted); font-size: 0.875rem; }

    .preguntas { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .preguntas li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; grid-template-areas: 'num enun ver' 'num acierto ver'; align-items: start; gap: var(--space-3xs) var(--space-s); padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); }
    .num-p { grid-area: num; display: inline-grid; place-items: center; min-width: 2.5rem; padding: 0.125rem var(--space-2xs); border-radius: var(--radius-pill); background: var(--color-primary-soft); color: var(--color-primary-ink); font-size: 0.8125rem; font-weight: 700; }
    .enunciado { grid-area: enun; min-width: 0; overflow-wrap: anywhere; }
    .acierto { grid-area: acierto; display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); font-size: 0.8125rem; }
    .valor { font-weight: 700; }
    .barra { display: inline-block; width: 4.5rem; height: 0.375rem; border-radius: var(--radius-pill); background: var(--color-border); overflow: hidden; }
    .barra span { display: block; height: 100%; }
    .success { color: var(--color-success-ink); } .warning { color: var(--color-warning-ink); } .danger { color: var(--color-danger-ink); }
    .barra .success { background: var(--color-success); } .barra .warning { background: var(--color-warning); } .barra .danger { background: var(--color-danger); }
    .alerta { background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .ver { grid-area: ver; display: inline-flex; align-items: center; gap: var(--space-3xs); align-self: center; font-size: 0.875rem; font-weight: 600; white-space: nowrap; }

    /* position: relative: el texto oculto (sr-only, absoluto) de las celdas se recorta y se desplaza con la tabla, en vez de ensanchar la página. */
    .marco { position: relative; overflow-x: auto; border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); }
    .matriz { width: 100%; border-collapse: collapse; font-size: 0.9375rem; }
    .matriz th, .matriz td { padding: var(--space-xs) var(--space-s); border-bottom: 1px solid var(--color-border); }
    .matriz tr:last-child > * { border-bottom: 0; }
    .matriz thead th { background: var(--color-surface-muted); color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 600; text-align: center; white-space: nowrap; }
    .matriz .nombre { position: sticky; left: 0; z-index: 1; min-width: 9rem; background: var(--color-surface); text-align: left; font-weight: 600; }
    .matriz thead .nombre { background: var(--color-surface-muted); }
    .matriz .cel { min-width: 3rem; text-align: center; }
    .matriz td.cel > app-icon { vertical-align: middle; }
    .matriz td.correcta { background: var(--color-success-soft); color: var(--color-success-ink); }
    .matriz td.incorrecta { background: var(--color-danger-soft); color: var(--color-danger-ink); }
    .matriz td.sin_responder, .matriz td.no_vista { color: var(--color-ink-muted); }
    .matriz .total { white-space: nowrap; }
    .leyenda { display: flex; flex-wrap: wrap; gap: var(--space-xs) var(--space-m); margin: var(--space-xs) 0 0; padding: 0; list-style: none; color: var(--color-ink-muted); font-size: 0.8125rem; }
    .leyenda li { display: inline-flex; align-items: center; gap: var(--space-2xs); }
    .marca { display: inline-grid; place-items: center; width: 1.5rem; height: 1.5rem; border-radius: var(--radius-control); }
    .marca.correcta { background: var(--color-success-soft); color: var(--color-success-ink); }
    .marca.incorrecta { background: var(--color-danger-soft); color: var(--color-danger-ink); }
    .marca.sin_responder, .marca.no_vista { background: var(--color-surface); border: 1px solid var(--color-border); }
    .vacio { display: flex; align-items: center; gap: var(--space-2xs); margin: 0; color: var(--color-success-ink); }

    @media (max-width: 40rem) {
      .cabecera { grid-template-columns: auto minmax(0, 1fr); padding: var(--space-s); }
      .cifras { grid-column: 2; grid-auto-flow: column; justify-content: start; align-items: center; gap: var(--space-s); justify-items: start; }
      .detalle { padding: var(--space-s); }
      .preguntas li { grid-template-columns: auto minmax(0, 1fr); grid-template-areas: 'num enun' 'acierto acierto' 'ver ver'; }
      .acierto { padding-left: 0; }
    }
  `,
})
export class ObjetivosResultadosComponent {
  protected readonly store = inject(ActividadResultadosStore);
  private readonly route = inject(ActivatedRoute);
  private readonly params = toSignal(this.route.queryParamMap, { initialValue: this.route.snapshot.queryParamMap });

  protected readonly buscar = signal('');
  protected readonly eje = signal('');
  protected readonly orden = signal<Orden>('logro');
  private readonly oaFiltrado = signal<number | null>(null);
  private readonly abiertos = signal<ReadonlySet<number>>(new Set());

  protected readonly fmt = formatearPorcentaje;
  protected readonly tono = tonoPorLogro;
  protected readonly ROTULO: Record<EstadoRespuestaOA, string> = {
    correcta: 'Acertó', incorrecta: 'Se equivocó', sin_responder: 'La vio y no respondió', no_vista: 'No la encontró',
  };

  constructor() {
    // Los enlaces de otras secciones llegan con ?eje= o ?oa= y dejan el filtro ya aplicado.
    effect(() => {
      const p = this.params();
      if (p.get('eje')) this.eje.set(p.get('eje')!);
      const oa = Number(p.get('oa'));
      if (oa) {
        this.oaFiltrado.set(oa);
        this.abiertos.set(new Set([oa]));
      }
    });
  }

  protected readonly ejes = computed<BarItem[]>(() =>
    (this.store.curso()?.desempeno_por_eje ?? []).map(e => ({
      id: e.id_eje, etiqueta: e.nombre_eje, valor: e.promedio_logro, detalle: `${e.n_alumnos} estudiantes`,
    })));

  protected readonly nombresEjes = computed(() =>
    [...new Set((this.store.exploracion()?.oas ?? []).map(o => o.eje))].sort((a, b) => a.localeCompare(b, 'es')));

  protected readonly filas = computed<ObjetivoExplorable[]>(() => {
    const texto = this.buscar().toLocaleLowerCase('es');
    const eje = this.eje();
    const oa = this.oaFiltrado();
    const lista = (this.store.exploracion()?.oas ?? []).filter(o =>
      (!eje || o.eje === eje) && (!oa || o.id_oa === oa) &&
      `${o.codigo} ${o.descripcion}`.toLocaleLowerCase('es').includes(texto));
    const orden = this.orden();
    return lista.sort((a, b) =>
      orden === 'codigo' ? a.codigo.localeCompare(b.codigo, 'es', { numeric: true })
        : orden === 'apoyo' ? b.estudiantes.length - a.estudiantes.length
        : (a.logro ?? 101) - (b.logro ?? 101));
  });

  protected abierto(id: number): boolean { return this.abiertos().has(id); }

  protected alternar(id: number): void {
    const siguiente = new Set(this.abiertos());
    if (!siguiente.delete(id)) siguiente.add(id);
    this.abiertos.set(siguiente);
  }

  /** Estudiantes por reforzar de menor a mayor logro en el objetivo (y por nombre si empatan). */
  protected ordenados(o: ObjetivoExplorable): EstudianteOA[] {
    return [...o.estudiantes].sort((a, b) => a.logro - b.logro || a.nombre.localeCompare(b.nombre, 'es'));
  }

  protected estadoDe(s: EstudianteOA, p: PreguntaOA): EstadoRespuestaOA {
    return s.resultados?.[p.id_pregunta] ?? 'no_vista';
  }

  /** La pregunta del objetivo con menor acierto del curso; solo si hay varias y no están todas igual. */
  protected masDificil(o: ObjetivoExplorable): number | null {
    const con = o.preguntas.filter(p => p.tasa_acierto != null);
    if (con.length < 2) return null;
    const menor = Math.min(...con.map(p => p.tasa_acierto!));
    if (menor === Math.max(...con.map(p => p.tasa_acierto!))) return null;
    return con.find(p => p.tasa_acierto === menor)!.id_pregunta;
  }

  protected elegirEje(nombre: string): void {
    this.eje.set(this.eje() === nombre ? '' : nombre);
    this.oaFiltrado.set(null);
  }

  protected limpiar(): void {
    this.buscar.set('');
    this.eje.set('');
    this.oaFiltrado.set(null);
  }
}
