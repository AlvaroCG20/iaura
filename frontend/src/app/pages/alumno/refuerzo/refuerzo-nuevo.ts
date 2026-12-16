import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, computed, effect, inject, signal, untracked } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import {
  CONFIG_REFUERZO_POR_DEFECTO, ConfigRefuerzo, ContextoRefuerzo, Dificultad, OpcionesRefuerzo, QueReforzar, TiempoRefuerzo,
} from '../../../core/models/refuerzo.model';
import { ActividadRealizada } from '../../../core/models/usuario.model';
import { AlumnoService } from '../../../core/services/alumno.service';
import { RefuerzoService } from '../../../core/services/refuerzo.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { GrupoOpcionesComponent, OpcionGrupo } from '../../../shared/refuerzo/grupo-opciones';
import { CardComponent } from '../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

const QUE_REFORZAR: OpcionGrupo[] = [
  { valor: 'lo_que_necesito', titulo: 'Lo que más necesito', descripcion: 'Se enfoca en las preguntas que respondiste mal o dejaste sin responder.' },
  { valor: 'toda_la_actividad', titulo: 'Toda la actividad', descripcion: 'Ejercicios de todos los temas, empezando por los que más te costaron.' },
  { valor: 'elegir_temas', titulo: 'Elegir temas', descripcion: 'Tú decides qué temas practicar.' },
];
const DIFICULTAD: OpcionGrupo[] = [
  { valor: 'progresiva', titulo: 'Progresiva', descripcion: 'Parte más sencilla y termina al nivel de tu actividad. Recomendada.' },
  { valor: 'igual', titulo: 'Igual que tu actividad', descripcion: 'Todos los ejercicios con la misma exigencia que las preguntas originales.' },
];

const CADA_MS_NOMBRES = 5000;
const MAX_REINTENTOS_NOMBRES = 12;

/** Formulario para crear una actividad de refuerzo. La IA se invoca solo al confirmar. */
@Component({
  selector: 'app-refuerzo-nuevo',
  imports: [RouterLink, DatePipe, CardComponent, PageHeaderComponent, GrupoOpcionesComponent, ConfirmDialogComponent, SkeletonComponent,
    ErrorStateComponent, EmptyStateComponent, IconComponent, StatusPillComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Crear actividad de refuerzo"
        subtitulo="Ejercicios nuevos, con otros números y situaciones, y su resolución paso a paso para comparar."
        [migajas]="[{ label: 'Refuerzo', link: '/alumno/refuerzo' }, { label: 'Crear' }]" />

      @if (errorCarga()) {
        <app-error-state [mensaje]="errorCarga()!" (reintentar)="cargarOpciones()" />
      } @else if (actividades() === null && idParticipacion() === null) {
        <app-skeleton variante="row" [cantidad]="3" />
      } @else if (idParticipacion() === null) {
        @if (elegibles().length === 0) {
          <app-empty-state titulo="Aún no tienes actividades con resultados"
            descripcion="Podrás crear un refuerzo cuando tu docente cierre una actividad que hayas enviado." icono="hourglass" />
        } @else {
          <app-card titulo="¿Sobre qué actividad quieres practicar?" descripcion="Los ejercicios se crean a partir de las preguntas de esa actividad.">
            <ul class="actividades">
              @for (a of elegibles(); track a.id_participacion) {
                <li><a class="btn btn-secondary" [routerLink]="[]" [queryParams]="{ participacion: a.id_participacion }">{{ a.nombre_actividad }} · {{ a.fecha_inicio | date: 'dd-MM-yyyy' }}</a></li>
              }
            </ul>
          </app-card>
        }
      } @else if (opciones(); as o) {
        @if (o.cupo_restante === 0) {
          <app-empty-state titulo="Ya usaste tus actividades de refuerzo" descripcion="Cada estudiante puede crear hasta {{ o.cupo_total }}. Puedes volver a resolver las que ya tienes." icono="dumbbell">
            <a class="btn btn-secondary" routerLink="/alumno/refuerzo">Ver mis actividades de refuerzo</a>
          </app-empty-state>
        } @else {
          @if (o.nombres_pendientes) {
            <p class="nota-metodo" role="status">Estamos preparando los nombres de algunos temas para que se entiendan mejor. Se actualizarán solos en unos segundos.</p>
          }
          <p class="nota-metodo">Base: <strong>{{ o.nombre_actividad }}</strong>@if (o.nivel_estudiante) {<span> · Tu curso: {{ o.nivel_estudiante }}</span>}. Te {{ o.cupo_restante === 1 ? 'queda' : 'quedan' }} {{ o.cupo_restante }} de {{ o.cupo_total }} actividades de refuerzo.</p>

          <form class="formulario" (submit)="enviar($event)" novalidate>
            <app-card>
              <div class="bloque">
                <app-grupo-opciones legend="¿Qué quieres reforzar?" nombre="que_reforzar" [opciones]="opcionesQueReforzar" [(valor)]="queReforzar" />
                @if (queReforzar() === 'elegir_temas') {
                  <fieldset class="temas">
                    <legend>Elige uno o más temas</legend>
                    @for (t of o.temas; track t.id_oa) {
                      <label class="tema">
                        <input type="checkbox" [checked]="temasElegidos().has(t.id_oa)" (change)="alternarTema(t.id_oa)" />
                        <span><strong>{{ t.tema }}</strong>
                          @if (t.recomendado) { <app-status-pill texto="Te conviene practicarlo" tono="warning" /> }
                          @if (t.explicacion) { <span class="descripcion">{{ t.explicacion }}</span> }
                        </span>
                      </label>
                    }
                    @if (temasElegidos().size === 0) { <p class="error" role="alert">Elige al menos un tema.</p> }
                  </fieldset>
                }
              </div>
            </app-card>

            <app-card>
              <div class="bloque">
                <app-grupo-opciones legend="¿Cuántos ejercicios?" nombre="cantidad" [opciones]="opcionesCantidad()" [(valor)]="cantidad" />
                <app-grupo-opciones legend="¿Qué tan difícil?" nombre="dificultad" [opciones]="opcionesDificultad" [(valor)]="dificultad" />
                <app-grupo-opciones legend="¿Con contexto o sin contexto?" nombre="contexto" [opciones]="opcionesContexto()" [(valor)]="contexto"
                  ayuda="El contexto es la historia del problema: una compra, un deporte, un juego…" />
              </div>
            </app-card>

            <app-card>
              <app-grupo-opciones legend="¿Con o sin tiempo?" nombre="tiempo" [opciones]="opcionesTiempo()" [(valor)]="tiempo"
                ayuda="Con la modalidad libre puedes salir y volver cuando quieras. El simulacro sirve para practicar como en una evaluación." />
            </app-card>

            <p class="aviso-ia"><app-icon name="sparkles" [size]="16" /> La actividad la crea una inteligencia artificial y demora cerca de un minuto. Puedes salir y volver: quedará en tu historial. La IA puede equivocarse; la resolución te ayuda a comparar.</p>

            @if (errorCrear()) { <p class="error" role="alert">{{ errorCrear() }}</p> }
            <div class="acciones">
              <a class="btn btn-ghost" routerLink="/alumno/refuerzo">Cancelar</a>
              <button type="submit" class="btn btn-primary" [disabled]="!valido() || creando()" [attr.aria-busy]="creando()">
                <app-icon name="sparkles" [size]="18" /> {{ creando() ? 'Creando…' : 'Crear mi actividad' }}
              </button>
            </div>
          </form>

          <app-confirm-dialog [open]="confirmando()" variant="primary" title="¿Crear esta actividad de refuerzo?"
            [description]="'Usarás 1 de tus ' + o.cupo_restante + ' actividades de refuerzo disponibles. Una vez creada no se puede borrar.'"
            confirmLabel="Sí, crearla" cancelLabel="Todavía no" (confirm)="crear()" (cancel)="confirmando.set(false)" />
        }
      } @else {
        <app-skeleton variante="row" [cantidad]="4" />
      }
    </div>
  `,
  styles: `
    .actividades { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    .formulario { display: grid; gap: var(--space-m); }
    .bloque { display: grid; gap: var(--space-m); }
    .temas { display: grid; gap: var(--space-xs); margin: var(--space-s) 0 0; padding: 0; border: 0; }
    .temas legend { padding: 0; font-weight: 650; margin-bottom: var(--space-2xs); }
    .tema { display: flex; align-items: flex-start; gap: var(--space-xs); padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-control); }
    .tema input { flex: none; width: 1.125rem; height: 1.125rem; margin-top: 0.2rem; accent-color: var(--color-primary); }
    .tema span { display: grid; gap: var(--space-3xs); }
    .descripcion { color: var(--color-ink-muted); font-size: 0.875rem; }
    .aviso-ia { display: flex; gap: var(--space-2xs); align-items: flex-start; margin: 0; color: var(--color-ink-muted); font-size: 0.9375rem; }
    .error { margin: 0; color: var(--color-danger-ink); font-weight: 500; }
    .acciones { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--space-xs); }
  `,
})
export class RefuerzoNuevoComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly api = inject(RefuerzoService);
  private readonly alumno = inject(AlumnoService);
  private readonly destroyRef = inject(DestroyRef);
  private temporizador: ReturnType<typeof setTimeout> | null = null;
  private intentosNombres = 0;

  protected readonly opcionesQueReforzar = QUE_REFORZAR;
  protected readonly opcionesDificultad = DIFICULTAD;

  protected readonly idParticipacion = signal<number | null>(null);
  protected readonly actividades = signal<ActividadRealizada[] | null>(null);
  protected readonly opciones = signal<OpcionesRefuerzo | null>(null);
  protected readonly errorCarga = signal<string | null>(null);
  protected readonly errorCrear = signal('');
  protected readonly creando = signal(false);
  protected readonly confirmando = signal(false);

  protected readonly queReforzar = signal<string | number>(CONFIG_REFUERZO_POR_DEFECTO.que_reforzar);
  protected readonly cantidad = signal<string | number>(CONFIG_REFUERZO_POR_DEFECTO.cantidad);
  protected readonly dificultad = signal<string | number>(CONFIG_REFUERZO_POR_DEFECTO.dificultad);
  protected readonly contexto = signal<string | number>(CONFIG_REFUERZO_POR_DEFECTO.contexto);
  protected readonly tiempo = signal<string | number>(CONFIG_REFUERZO_POR_DEFECTO.tiempo);
  protected readonly temasElegidos = signal<Set<number>>(new Set());
  private temasSugeridos = false;

  protected readonly elegibles = computed(() => (this.actividades() ?? []).filter(a => a.resultados_disponibles));
  protected readonly valido = computed(() => this.queReforzar() !== 'elegir_temas' || this.temasElegidos().size > 0);

  /** Un tercio, dos tercios y el total de preguntas de la actividad; la última siempre es la «completa». */
  protected readonly opcionesCantidad = computed<OpcionGrupo[]>(() => {
    const tamanos = this.opciones()?.cantidades ?? [];
    return tamanos.map((n, i) => ({
      valor: n, titulo: `${n} ${n === 1 ? 'ejercicio' : 'ejercicios'}`,
      descripcion: i === tamanos.length - 1 ? 'Completa: tantos ejercicios como preguntas tuvo tu actividad.' : i === 0 ? 'Rápida.' : 'Intermedia.',
    }));
  });

  protected readonly opcionesContexto = computed<OpcionGrupo[]>(() => [
    { valor: 'cotidiano', titulo: 'Situaciones cotidianas', descripcion: 'Problemas con compras, deporte, cocina, transporte…' },
    { valor: 'intereses', titulo: 'Con mis intereses', descripcion: 'Usa cosas que te gustan, como tus equipos o juegos.',
      deshabilitada: !this.opciones()?.tiene_intereses, motivo: 'Aún no tienes intereses guardados.' },
    { valor: 'sin_contexto', titulo: 'Sin contexto', descripcion: 'Ejercicios directos de cálculo, sin historia.' },
  ]);
  protected readonly opcionesTiempo = computed<OpcionGrupo[]>(() => {
    const original = this.opciones()?.tiempo_original_seg ?? null;
    return [
      { valor: 'libre', titulo: 'Libre', descripcion: 'Sin límite de tiempo. Puedes salir y volver cuando quieras. Recomendada.' },
      { valor: 'simulacro', titulo: 'Simulacro', descripcion: original
          ? `Con el mismo tiempo de tu actividad: ${Math.round(original / 60)} minutos. El tiempo corre sin pausa.` : 'Con el mismo tiempo de tu actividad.',
        deshabilitada: !original, motivo: 'Tu actividad no tenía tiempo límite.' },
    ];
  });

  constructor() {
    const param = Number(this.route.snapshot.queryParamMap.get('participacion'));
    this.destroyRef.onDestroy(() => this.temporizador && clearTimeout(this.temporizador));
    this.idParticipacion.set(Number.isFinite(param) && param > 0 ? param : null);
    this.route.queryParamMap.subscribe(p => {
      const id = Number(p.get('participacion'));
      this.idParticipacion.set(Number.isFinite(id) && id > 0 ? id : null);
    });
    effect(() => {
      if (this.idParticipacion() === null) this.cargarActividades();
      else this.cargarOpciones();
    });
    // Al cargar las opciones se parte por el tamaño del medio (la primera vez; si el estudiante ya eligió, se respeta).
    effect(() => {
      const tamanos = this.opciones()?.cantidades ?? [];
      if (!tamanos.length || tamanos.includes(Number(untracked(this.cantidad)))) return;
      this.cantidad.set(tamanos[Math.floor((tamanos.length - 1) / 2)]);
    });
    // Al elegir temas se sugieren los que más conviene practicar.
    effect(() => {
      if (this.queReforzar() !== 'elegir_temas' || this.temasSugeridos) return;
      const temas = this.opciones()?.temas;
      if (!temas) return;
      this.temasSugeridos = true;  // solo la primera vez: si luego desmarca todo, se respeta
      const recomendados = temas.filter(t => t.recomendado).map(t => t.id_oa);
      if (recomendados.length) this.temasElegidos.set(new Set(recomendados));
    });
  }

  protected cargarActividades(): void {
    this.errorCarga.set(null);
    this.alumno.getActividades().subscribe({
      next: a => this.actividades.set(a),
      error: () => this.errorCarga.set('No pudimos cargar tus actividades.'),
    });
  }

  protected cargarOpciones(): void {
    const id = this.idParticipacion();
    if (id === null) return;
    this.errorCarga.set(null);
    this.opciones.set(null);
    this.api.opciones(id).subscribe({
      next: o => { this.opciones.set(o); this.vigilarNombres(o); },
      error: (e: HttpErrorResponse) => this.errorCarga.set(e.error?.detail ?? 'No pudimos preparar las opciones de tu refuerzo.'),
    });
  }

  /** Si faltaban nombres sencillos, el servidor los está preparando: se vuelve a pedir sin mover lo que el estudiante ya eligió. */
  private vigilarNombres(o: OpcionesRefuerzo): void {
    if (this.temporizador) clearTimeout(this.temporizador);
    if (!o.nombres_pendientes || this.intentosNombres >= MAX_REINTENTOS_NOMBRES) return;
    this.intentosNombres += 1;
    this.temporizador = setTimeout(() => {
      const id = this.idParticipacion();
      if (id === null) return;
      this.api.opciones(id).subscribe({ next: nuevas => { this.opciones.set(nuevas); this.vigilarNombres(nuevas); } });
    }, CADA_MS_NOMBRES);
  }

  protected alternarTema(id: number): void {
    this.temasElegidos.update(set => {
      const nuevo = new Set(set);
      if (nuevo.has(id)) nuevo.delete(id);
      else nuevo.add(id);
      return nuevo;
    });
  }

  /** Se enviaba el formulario del navegador (recarga de página): aquí solo se pide confirmar antes de usar un cupo. */
  protected enviar(evento: Event): void {
    evento.preventDefault();
    this.pedirConfirmacion();
  }

  protected pedirConfirmacion(): void {
    if (this.valido() && !this.creando()) this.confirmando.set(true);
  }

  protected crear(): void {
    const id = this.idParticipacion();
    if (id === null) return;
    this.confirmando.set(false);
    this.creando.set(true);
    this.errorCrear.set('');
    const config: ConfigRefuerzo = {
      que_reforzar: this.queReforzar() as QueReforzar, temas: this.queReforzar() === 'elegir_temas' ? [...this.temasElegidos()] : [],
      cantidad: Number(this.cantidad()), dificultad: this.dificultad() as Dificultad,
      contexto: this.contexto() as ContextoRefuerzo, tiempo: this.tiempo() as TiempoRefuerzo,
    };
    this.api.crear(id, config).subscribe({
      next: r => void this.router.navigate(['/alumno/refuerzo', r.id]),
      error: (e: HttpErrorResponse) => {
        this.creando.set(false);
        this.errorCrear.set(typeof e.error?.detail === 'string' ? e.error.detail : 'No pudimos crear tu actividad. Revisa las opciones e inténtalo de nuevo.');
      },
    });
  }
}
