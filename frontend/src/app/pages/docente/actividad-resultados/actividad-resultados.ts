import { ChangeDetectionStrategy, Component, DestroyRef, computed, effect, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Title } from '@angular/platform-browser';
import { ActivatedRoute, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { PermisosService } from '../../../core/services/permisos.service';
import { ConfirmDialogComponent } from '../../../shared/components/confirm-dialog/confirm-dialog';
import { CardComponent } from '../../../shared/ui/card/card';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { InfoTipComponent } from '../../../shared/ui/info-tip/info-tip';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { EstudiantesEnCursoComponent } from './en-curso/estudiantes-en-curso';
import { PreguntasActividadComponent } from './en-curso/preguntas-actividad';
import { ActividadResultadosStore } from './actividad-resultados.store';

/** Marco de la pantalla de resultados: encabezado, población analizada y secciones (rutas hijas). */
@Component({
  selector: 'app-actividad-resultados',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, PageHeaderComponent, CardComponent, InfoTipComponent,
    SkeletonComponent, ErrorStateComponent, ConfirmDialogComponent, EstudiantesEnCursoComponent, PreguntasActividadComponent],
  providers: [ActividadResultadosStore],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="titulo()" [subtitulo]="subtitulo()" [migajas]="migajas()">
        @if (store.estado() === 'listo') {
          <div acciones class="poblacion">
            <a class="btn btn-secondary" routerLink="/docente/reportes"
              [queryParams]="{ tipo: 'informe_actividad', curso: store.curso()?.id_curso_anio, sesion: store.idSesion() }">Descargar informe</a>
            <div class="segmentado" role="group" aria-label="Estudiantes incluidos en el análisis">
              <button type="button" [attr.aria-pressed]="store.incluirNoFinalizados()" (click)="store.cambiarPoblacion(true)">Todos los que ingresaron</button>
              <button type="button" [attr.aria-pressed]="!store.incluirNoFinalizados()" (click)="store.cambiarPoblacion(false)">Solo recorrido completo</button>
            </div>
            <app-info-tip etiqueta="los estudiantes incluidos"
              texto="«Todos los que ingresaron» considera a quien envió la actividad. Quien cerró el juego sin enviarla no deja información y se cuenta como quien no ingresó. «Solo recorrido completo» considera únicamente a quien, además, descubrió todas las preguntas." />
          </div>
        }
      </app-page-header>

      @if (store.estado() !== 'en_curso' && store.estado() !== 'programada') {
        <nav class="secciones" aria-label="Secciones de resultados">
          @for (s of secciones(); track s.ruta) {
            <a [routerLink]="s.ruta" routerLinkActive="activa" ariaCurrentWhenActive="page">{{ s.etiqueta }}</a>
          }
        </nav>
      }

      @if (store.estado() !== 'listo') {
        @switch (store.estado()) {
          @case ('cargando') { <div class="rejilla"><app-skeleton variante="tile" [cantidad]="4" /></div> }
          @case ('error') { <app-error-state mensaje="No pudimos cargar los resultados de esta actividad." (reintentar)="store.cargar()" /> }
          @case ('programada') {
            <app-card titulo="Esta actividad aún no empieza" descripcion="Está programada para más adelante: todavía nadie puede responderla. Cuando se abra y se cierre, aquí verás los resultados.">
              @if (puedeContextualizar) {
                <div class="acciones-cierre"><a class="btn btn-secondary" [routerLink]="['/docente/contextualizacion', store.idSesion()]">Ir a Contextualización IA</a></div>
              }
            </app-card>
            <app-preguntas-actividad [idSesion]="store.idSesion()" />
          }
          @case ('en_curso') {
            <app-card titulo="Esta actividad sigue abierta" descripcion="Los estudiantes todavía pueden responder. Al cerrarla se calcula el análisis final y esta pantalla mostrará los resultados.">
              @if (store.errorCierre()) { <p class="aviso-error" role="alert">No pudimos cerrar la actividad. Revisa su estado e inténtalo nuevamente.</p> }
              <div class="acciones-cierre">
                <button type="button" class="btn btn-danger" [disabled]="store.cerrando()" (click)="confirmandoCierre.set(true)">
                  {{ store.cerrando() ? 'Cerrando…' : 'Cerrar actividad' }}
                </button>
                @if (puedeContextualizar) {
                  <a class="btn btn-secondary" [routerLink]="['/docente/contextualizacion', store.idSesion()]">Ir a Contextualización IA</a>
                }
              </div>
            </app-card>
            <app-estudiantes-en-curso [idSesion]="store.idSesion()" />
            <app-preguntas-actividad [idSesion]="store.idSesion()" />
          }
        }
      } @else {
        <router-outlet />
      }
    </div>

    <app-confirm-dialog [open]="confirmandoCierre()" title="¿Cerrar esta actividad?"
      description="Los estudiantes ya no podrán enviar respuestas y se calculará el análisis final. Esta acción no se puede deshacer."
      confirmLabel="Cerrar actividad" cancelLabel="Mantener abierta"
      (confirm)="cerrar()" (cancel)="confirmandoCierre.set(false)" />
  `,
  styles: `
    .poblacion { display: flex; align-items: center; gap: var(--space-3xs); }
    .secciones { display: flex; gap: var(--space-3xs); margin-bottom: var(--space-m); overflow-x: auto; border-bottom: 1px solid var(--color-border); }
    .secciones a { position: relative; flex: none; display: inline-flex; align-items: center; min-height: 2.75rem; padding: var(--space-2xs) var(--space-s); border-radius: var(--radius-control) var(--radius-control) 0 0; color: var(--color-ink-muted); font-weight: 600; text-decoration: none; white-space: nowrap; transition: color var(--dur-fast) var(--ease), background var(--dur-fast) var(--ease); }
    .secciones a:hover { background: var(--color-surface-muted); color: var(--color-ink); }
    .secciones a.activa { color: var(--color-primary); }
    .secciones a.activa::after { content: ''; position: absolute; inset: auto 0 -1px; height: 2px; background: var(--color-primary); }
    .rejilla { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(14rem, 100%), 1fr)); gap: var(--space-m); }
    .aviso-error { margin: 0 0 var(--space-xs); color: var(--color-danger-ink); }
    .acciones-cierre { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
  `,
})
export class ActividadResultadosComponent {
  protected readonly store = inject(ActividadResultadosStore);
  private readonly route = inject(ActivatedRoute);
  private readonly permisos = inject(PermisosService);
  private readonly title = inject(Title);

  protected readonly confirmandoCierre = signal(false);
  protected readonly puedeContextualizar = this.permisos.puedeContextualizarSync();

  // Antes de que la actividad se cierre no hay resultados: el título lo dice, en vez de prometer «Resultados».
  protected readonly titulo = computed(() =>
    this.store.estado() === 'programada' ? 'Actividad programada' : this.store.estado() === 'en_curso' ? 'Actividad en curso' : (this.store.curso()?.nombre_actividad ?? 'Resultados de la actividad'));
  protected readonly subtitulo = computed(() => {
    if (this.store.estado() === 'programada') return 'Los resultados estarán disponibles cuando la actividad se haya realizado y cerrado.';
    if (this.store.estado() === 'en_curso') return 'Los resultados estarán disponibles cuando cierres la actividad.';
    const c = this.store.curso();
    return c ? `${c.n_ingresaron} de ${c.n_matriculados} estudiantes matriculados participaron.` : 'Resultados de la actividad';
  });
  protected readonly migajas = computed(() => [
    { label: 'Actividades', link: '/docente/actividades' },
    { label: this.titulo() },
  ]);
  protected readonly secciones = computed(() => [
    { ruta: 'resumen', etiqueta: 'Resumen' },
    { ruta: 'objetivos', etiqueta: 'Objetivos de aprendizaje' },
    { ruta: 'estudiantes', etiqueta: 'Estudiantes' },
    { ruta: 'calificaciones', etiqueta: 'Calificaciones' },
    { ruta: 'preguntas', etiqueta: 'Preguntas' },
  ]);

  constructor() {
    this.route.paramMap.pipe(takeUntilDestroyed()).subscribe(p => this.store.iniciar(Number(p.get('id'))));
    inject(DestroyRef).onDestroy(() => this.store.cancelar());
    effect(() => {
      if (this.store.estado() === 'en_curso') this.title.setTitle('Actividad en curso | IAura');
      if (this.store.estado() === 'programada') this.title.setTitle('Actividad programada | IAura');
    });
  }

  protected cerrar(): void {
    this.confirmandoCierre.set(false);
    this.store.cerrarActividad();
  }
}
