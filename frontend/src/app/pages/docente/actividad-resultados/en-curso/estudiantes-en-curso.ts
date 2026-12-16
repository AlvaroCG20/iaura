import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, ElementRef, computed, inject, input, signal, viewChild } from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { EMPTY, Subject, catchError, merge, switchMap, timer } from 'rxjs';
import { TonoEtiqueta } from '../../../../core/i18n/etiquetas';
import { AlumnoSesionItem } from '../../../../core/models/analitica.model';
import { PreguntasEstudiante } from '../../../../core/models/ia.model';
import { AnaliticaService } from '../../../../core/services/analitica.service';
import { IaService } from '../../../../core/services/ia.service';
import { PermisosService } from '../../../../core/services/permisos.service';
import { SesionService } from '../../../../core/services/sesion.service';
import { MathTextComponent } from '../../../../shared/components/math-text/math-text';
import { CardComponent } from '../../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../../shared/ui/icon/icon';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../../shared/ui/status-pill/status-pill';

type Participacion = 'finalizo' | 'participando' | 'sin_ingresar';

interface EstadoFila {
  clave: Participacion;
  texto: string;
  tono: TonoEtiqueta;
  icono: 'circle-check' | 'hourglass' | 'user';
}

const ESTADOS: Record<Participacion, EstadoFila> = {
  finalizo: { clave: 'finalizo', texto: 'Finalizó', tono: 'success', icono: 'circle-check' },
  participando: { clave: 'participando', texto: 'Participando', tono: 'primary', icono: 'hourglass' },
  sin_ingresar: { clave: 'sin_ingresar', texto: 'Sin ingresar', tono: 'neutral', icono: 'user' },
};

type PreguntasDe = { estado: 'cargando' } | { estado: 'error' } | { estado: 'listo'; datos: PreguntasEstudiante };

const REFRESCO_MS = 15000;

/** Estudiantes de una actividad en curso: quién ingresó o terminó, y las preguntas que recibe cada uno en un panel aparte. */
@Component({
  selector: 'app-estudiantes-en-curso',
  imports: [DatePipe, FormsModule, CardComponent, StatusPillComponent, IconComponent, MathTextComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <app-card titulo="Estudiantes de la actividad"
      descripcion="Quién ya ingresó y quién ya terminó. Se actualiza solo mientras la actividad está abierta.">
      @if (error() && !cargado()) {
        <app-error-state mensaje="No pudimos cargar la lista de estudiantes." (reintentar)="actualizar()" />
      } @else if (!cargado()) {
        <app-skeleton variante="row" [cantidad]="4" />
      } @else if (alumnos().length === 0) {
        <app-empty-state titulo="Aún no hay estudiantes en este curso" descripcion="Cuando haya estudiantes matriculados, aparecerán aquí." icono="users" />
      } @else {
        <div class="resumen" aria-live="polite">
          <span class="chip"><strong class="num">{{ conteo().participando + conteo().finalizo }}</strong> de <strong class="num">{{ alumnos().length }}</strong> han ingresado</span>
          <span class="chip chip-primario"><strong class="num">{{ conteo().participando }}</strong> participando</span>
          <span class="chip chip-exito"><strong class="num">{{ conteo().finalizo }}</strong> finalizó</span>
          <span class="chip"><strong class="num">{{ conteo().sin_ingresar }}</strong> sin ingresar</span>
        </div>
        <p class="leyenda"><strong>Participando:</strong> ingresó y aún no envía la actividad. <strong>Finalizó:</strong> ya la envió.</p>

        <div class="barra">
          <label>Buscar
            <input class="field" type="search" [ngModel]="buscar()" (ngModelChange)="buscar.set($event)" placeholder="Nombre o número" />
          </label>
          <span class="actualizado">
            @if (error()) { <span class="aviso" role="status">No pudimos actualizar. </span> }
            Actualizado {{ actualizado() | date: 'HH:mm:ss' }}
            <button type="button" class="btn btn-ghost btn-sm" (click)="actualizar()"><app-icon name="refresh-cw" [size]="14" /> Actualizar</button>
          </span>
        </div>

        @if (filtrados().length === 0) {
          <p class="vacio">Ningún estudiante coincide con la búsqueda.</p>
        } @else {
          <ul class="lista">
            @for (a of filtrados(); track a.id_usuario) {
              <li class="fila">
                <span class="marca" [class]="'marca ' + estadoDe(a).tono" aria-hidden="true"><app-icon [name]="estadoDe(a).icono" [size]="18" /></span>
                <div class="quien"><strong>{{ a.nombre_usuario }}</strong><span class="numero">{{ a.numero_estudiante }}</span></div>
                <app-status-pill [texto]="estadoDe(a).texto" [tono]="estadoDe(a).tono" />
                @if (puedeVerPreguntas) {
                  <button type="button" class="btn btn-secondary btn-sm" aria-haspopup="dialog" (click)="abrirPanel(a)">Ver preguntas</button>
                }
              </li>
            }
          </ul>
        }
      }
    </app-card>

    <dialog #panel class="panel" aria-labelledby="panel-titulo" (close)="alCerrarPanel()" (click)="alClicEnFondo($event)">
      @if (seleccionado(); as a) {
        <div class="panel-cuerpo">
          <header class="panel-cabeza">
            <div class="panel-titulos">
              <h2 id="panel-titulo">Preguntas de {{ a.nombre_usuario }}</h2>
              <p><span class="numero">{{ a.numero_estudiante }}</span> <app-status-pill [texto]="estadoDe(a).texto" [tono]="estadoDe(a).tono" /></p>
            </div>
            <button type="button" class="btn btn-secondary btn-sm" (click)="cerrarPanel()"><app-icon name="x" [size]="16" /> Cerrar</button>
            @if (datosDe(a.id_usuario); as d) {
              <nav class="indice" aria-label="Ir a una pregunta">
                @for (q of d.preguntas; track q.id_pregunta) {
                  <button type="button" class="num-pregunta" [class.ctx]="q.contextualizada"
                    [attr.aria-label]="'Pregunta ' + q.numero_pregunta + (q.contextualizada ? ', contextualizada' : ', base')"
                    (click)="irA(q.numero_pregunta)">{{ q.numero_pregunta }}</button>
                }
              </nav>
            }
          </header>

          <div class="panel-scroll" aria-live="polite">
            @switch (preguntas()[a.id_usuario]?.estado) {
              @case ('error') { <app-error-state mensaje="No pudimos cargar las preguntas de este estudiante." (reintentar)="cargarPreguntas(a.id_usuario)" /> }
              @case ('listo') {
                @if (datosDe(a.id_usuario); as d) {
                  @if (!d.es_grupo_experimental) {
                    <p class="nota" role="note">
                      <strong>Sala de control:</strong> los estudiantes reciben las preguntas originales.
                      @if (d.contextualizadas_disponibles > 0) {
                        Este estudiante tiene {{ d.contextualizadas_disponibles }} {{ d.contextualizadas_disponibles === 1 ? 'pregunta' : 'preguntas' }} con versión contextualizada lista, pero solo se entregan en la sala experimental (G3).
                      }
                    </p>
                  } @else if (d.contextualizadas_disponibles === 0) {
                    <p class="nota" role="note">Todavía no hay preguntas contextualizadas para este estudiante: recibe las preguntas base.</p>
                  }
                  <ol class="preguntas-lista">
                    @for (q of d.preguntas; track q.id_pregunta) {
                      <li class="pregunta" [id]="'pregunta-' + q.numero_pregunta">
                        <header>
                          <strong>Pregunta {{ q.numero_pregunta }}</strong>
                          @if (q.contextualizada) {
                            <span class="chip chip-primario">Contextualizada{{ q.categoria ? ' · ' + q.categoria : '' }}{{ q.interes ? ' · ' + q.interes : '' }}</span>
                          } @else {
                            <span class="chip">Pregunta base</span>
                          }
                        </header>
                        <div class="enunciado"><app-math-text [text]="q.enunciado" /></div>
                        <ul class="alternativas">
                          @for (alt of q.alternativas; track alt.id_alternativa; let i = $index) {
                            <li [class.correcta]="alt.es_correcta">
                              <strong>{{ letra(i) }})</strong> <app-math-text [text]="alt.texto" />
                              @if (alt.es_correcta) { <span class="chip chip-exito">Correcta</span> }
                            </li>
                          }
                        </ul>
                        @if (q.contextualizada) {
                          <details class="original">
                            <summary>Ver el enunciado original</summary>
                            <app-math-text [text]="q.enunciado_original" />
                          </details>
                        }
                      </li>
                    }
                  </ol>
                }
              }
              @default { <app-skeleton variante="row" [cantidad]="4" /> }
            }
          </div>
        </div>
      }
    </dialog>
  `,
  styles: `
    .resumen { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .chip-primario { background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .chip-exito { background: var(--color-success-soft); color: var(--color-success-ink); }
    .leyenda { margin: var(--space-xs) 0 0; color: var(--color-ink-muted); font-size: 0.875rem; }
    .barra { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: var(--space-s); margin: var(--space-s) 0; }
    .barra label { display: grid; gap: var(--space-3xs); min-width: min(18rem, 100%); color: var(--color-ink-muted); font-size: 0.8125rem; font-weight: 600; }
    .actualizado { display: inline-flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); color: var(--color-ink-muted); font-size: 0.8125rem; }
    .aviso { color: var(--color-warning-ink); font-weight: 600; }
    .vacio { margin: 0; color: var(--color-ink-muted); }
    .lista { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .fila { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-s); padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); }
    .marca { display: inline-grid; place-items: center; width: 2rem; height: 2rem; border-radius: 50%; }
    .marca.success { background: var(--color-success-soft); color: var(--color-success-ink); }
    .marca.primary { background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .marca.neutral { background: var(--color-surface-muted); color: var(--color-ink-muted); }
    .quien { display: grid; flex: 1 1 12rem; min-width: 0; }
    .numero { color: var(--color-ink-muted); font-size: 0.8125rem; }

    /* Panel lateral: la lista no crece; las preguntas se leen aquí, con su propio desplazamiento. */
    .panel { position: fixed; inset: 0 0 0 auto; width: min(100vw, 46rem); max-width: 100vw; height: 100dvh; max-height: 100dvh; margin: 0; padding: 0; border: 0; border-left: 1px solid var(--color-border); border-radius: var(--radius-card) 0 0 var(--radius-card); background: var(--color-surface); color: var(--color-ink); box-shadow: var(--shadow-md); }
    .panel::backdrop { background: var(--color-overlay); backdrop-filter: blur(2px); }
    .panel-cuerpo { display: grid; grid-template-rows: auto minmax(0, 1fr); height: 100%; }
    .panel-cabeza { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: var(--space-xs) var(--space-s); padding: var(--space-s) var(--space-m); border-bottom: 1px solid var(--color-border); background: var(--color-surface); }
    .panel-titulos { flex: 1 1 14rem; min-width: 0; }
    .panel-titulos h2 { font-size: var(--step-1); }
    .panel-titulos p { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); margin: var(--space-3xs) 0 0; }
    .indice { display: flex; flex-wrap: wrap; flex-basis: 100%; gap: var(--space-3xs); }
    .num-pregunta { min-width: 2rem; min-height: 2rem; padding: 0 var(--space-2xs); border: 1px solid var(--color-border-strong); border-radius: var(--radius-pill); background: var(--color-surface); color: var(--color-ink); font-size: 0.8125rem; font-weight: 600; }
    .num-pregunta:hover { border-color: var(--color-primary); }
    .num-pregunta.ctx { border-color: var(--color-primary); background: var(--color-primary-soft); color: var(--color-primary-ink); }
    .panel-scroll { display: grid; align-content: start; gap: var(--space-s); padding: var(--space-m); overflow-y: auto; overscroll-behavior: contain; background: var(--color-surface-muted); }
    .nota { margin: 0; padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-primary); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-primary-soft); color: var(--color-primary-ink); font-size: 0.875rem; }
    .preguntas-lista { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    .pregunta { display: grid; gap: var(--space-2xs); min-width: 0; padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface); overflow-wrap: anywhere; scroll-margin-top: var(--space-xs); }
    .pregunta > header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--space-xs); }
    .alternativas { display: grid; gap: var(--space-3xs); margin: 0; padding: 0; list-style: none; }
    .alternativas li { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-xs); }
    .alternativas li.correcta { font-weight: 600; }
    .original summary { cursor: pointer; color: var(--color-ink-muted); font-size: 0.875rem; }
    @media (max-width: 40rem) { .panel { border-radius: 0; border-left: 0; } }
  `,
})
export class EstudiantesEnCursoComponent {
  private readonly analitica = inject(AnaliticaService);
  private readonly ia = inject(IaService);

  readonly idSesion = input.required<number>();
  private readonly panel = viewChild.required<ElementRef<HTMLDialogElement>>('panel');

  /** Las preguntas de cada estudiante contienen contextualización: solo las ve quien puede contextualizar. */
  protected readonly puedeVerPreguntas = inject(PermisosService).puedeContextualizarSync();

  protected readonly alumnos = signal<AlumnoSesionItem[]>([]);
  protected readonly cargado = signal(false);
  protected readonly error = signal(false);
  protected readonly actualizado = signal(new Date());
  protected readonly buscar = signal('');
  protected readonly seleccionado = signal<AlumnoSesionItem | null>(null);
  protected readonly preguntas = signal<Record<number, PreguntasDe>>({});

  private readonly refrescar$ = new Subject<void>();

  protected readonly conteo = computed(() => {
    const c: Record<Participacion, number> = { finalizo: 0, participando: 0, sin_ingresar: 0 };
    for (const a of this.alumnos()) c[this.estadoDe(a).clave] += 1;
    return c;
  });

  protected readonly filtrados = computed(() => {
    const q = this.buscar().trim().toLowerCase();
    return q ? this.alumnos().filter(a => `${a.nombre_usuario} ${a.numero_estudiante}`.toLowerCase().includes(q)) : this.alumnos();
  });

  constructor() {
    // Carga al abrir, cada 15 s y cuando se pide; si falla, se conserva la lista anterior y se avisa.
    toObservable(this.idSesion).pipe(
      switchMap(id => merge(timer(0, REFRESCO_MS), this.refrescar$).pipe(
        switchMap(() => this.analitica.getAlumnosSesion(id).pipe(
          catchError(() => { this.error.set(true); return EMPTY; }),
        )),
      )),
      takeUntilDestroyed(),
    ).subscribe(lista => {
      this.alumnos.set(lista);
      this.cargado.set(true);
      this.error.set(false);
      this.actualizado.set(new Date());
    });
    // Mientras se sigue la actividad en vivo (la lista se actualiza sola) la sesión no se cierra por inactividad.
    const liberarSesion = inject(SesionService).mantenerActiva();
    // Si el componente se destruye con el panel abierto, la página no debe quedar bloqueada.
    inject(DestroyRef).onDestroy(() => { this.bloquearPagina(false); liberarSesion(); });
  }

  /** Finalizó = ya envió; participando = ingresó y aún no envía (sin participación no ingresó). */
  protected estadoDe(a: AlumnoSesionItem): EstadoFila {
    if (a.finalizo) return ESTADOS.finalizo;
    return a.id_participacion !== null ? ESTADOS.participando : ESTADOS.sin_ingresar;
  }

  protected letra(indice: number): string {
    return String.fromCharCode(65 + indice);
  }

  protected datosDe(idUsuario: number): PreguntasEstudiante | null {
    const p = this.preguntas()[idUsuario];
    return p?.estado === 'listo' ? p.datos : null;
  }

  protected actualizar(): void {
    this.refrescar$.next();
  }

  protected abrirPanel(alumno: AlumnoSesionItem): void {
    this.seleccionado.set(alumno);
    // Se vuelve a pedir cada vez: las asignaciones cambian cuando se aprueban plantillas.
    this.cargarPreguntas(alumno.id_usuario);
    const dialogo = this.panel().nativeElement;
    if (!dialogo.open) dialogo.showModal();
    this.bloquearPagina(true);
  }

  protected cerrarPanel(): void {
    const dialogo = this.panel().nativeElement;
    if (dialogo.open) dialogo.close();
  }

  /** Escape, el botón Cerrar o un clic fuera del panel terminan aquí. */
  protected alCerrarPanel(): void {
    this.seleccionado.set(null);
    this.bloquearPagina(false);
  }

  protected alClicEnFondo(evento: MouseEvent): void {
    if (evento.target === evento.currentTarget) this.cerrarPanel();
  }

  protected irA(numero: number): void {
    const destino = this.panel().nativeElement.querySelector(`#pregunta-${numero}`);
    const reducir = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    destino?.scrollIntoView({ block: 'start', behavior: reducir ? 'auto' : 'smooth' });
  }

  protected cargarPreguntas(idUsuario: number): void {
    this.preguntas.update(p => ({ ...p, [idUsuario]: { estado: 'cargando' } }));
    this.ia.getPreguntasEstudiante(this.idSesion(), idUsuario).subscribe({
      next: datos => this.preguntas.update(p => ({ ...p, [idUsuario]: { estado: 'listo', datos } })),
      error: () => this.preguntas.update(p => ({ ...p, [idUsuario]: { estado: 'error' } })),
    });
  }

  /** Mientras el panel está abierto, la página de fondo no se desplaza. */
  private bloquearPagina(bloquear: boolean): void {
    document.documentElement.style.overflow = bloquear ? 'hidden' : '';
  }
}
