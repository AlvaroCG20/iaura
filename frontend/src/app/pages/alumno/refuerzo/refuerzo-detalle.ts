import { HttpErrorResponse } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, DestroyRef, computed, effect, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { etiquetar } from '../../../core/i18n/etiquetas';
import { Refuerzo } from '../../../core/models/refuerzo.model';
import { RefuerzoService } from '../../../core/services/refuerzo.service';
import { SesionService } from '../../../core/services/sesion.service';
import { formatearTiempo } from '../../../shared/refuerzo/cuenta-regresiva';
import { CardComponent } from '../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';
import { RefuerzoResolverComponent } from './refuerzo-resolver';
import { RefuerzoResultadosComponent } from './refuerzo-resultados';

const CADA_MS = 3000;

/** Una actividad de refuerzo según su estado: creándose, lista, en curso (resolver) o finalizada (resultados). */
@Component({
  selector: 'app-refuerzo-detalle',
  imports: [RouterLink, CardComponent, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent,
    IconComponent, RefuerzoResolverComponent, RefuerzoResultadosComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="refuerzo()?.nombre ?? 'Actividad de refuerzo'"
        [subtitulo]="refuerzo()?.estado === 'finalizada' ? 'Revisa tus respuestas y compáralas con la resolución.' : 'Ejercicios nuevos creados para ti.'"
        [migajas]="[{ label: 'Refuerzo', link: '/alumno/refuerzo' }, { label: refuerzo()?.nombre ?? 'Actividad' }]" />

      @if (noEncontrado()) {
        <app-empty-state titulo="No encontramos esa actividad" descripcion="Puede que el enlace esté mal o que no sea tuya." icono="search">
          <a class="btn btn-secondary" routerLink="/alumno/refuerzo">Volver a mi refuerzo</a>
        </app-empty-state>
      } @else if (error()) {
        <app-error-state mensaje="No pudimos cargar tu actividad de refuerzo." (reintentar)="cargar()" />
      } @else if (refuerzo(); as r) {
        @if (aviso()) { <p class="aviso" role="status">{{ aviso() }}</p> }
        @switch (r.estado) {
          @case ('generando') {
            <app-card>
              <div class="generando" role="status" aria-live="polite">
                <p class="titulo"><app-icon name="sparkles" [size]="20" /> Estamos creando tus ejercicios…</p>
                <progress aria-label="Creando tu actividad de refuerzo"></progress>
                <p class="tenue">{{ r.mensaje }} Suele tardar cerca de un minuto.</p>
              </div>
              <a class="btn btn-ghost" routerLink="/alumno/refuerzo">Volver a mi refuerzo</a>
            </app-card>
          }
          @case ('error') {
            <app-error-state [mensaje]="r.mensaje ?? 'No pudimos crear tu actividad esta vez.'" />
            <div class="acciones"><a class="btn btn-secondary" routerLink="/alumno/refuerzo">Volver a mi refuerzo</a></div>
          }
          @case ('lista') {
            <app-card titulo="Tu actividad está lista" descripcion="Revisa cómo es y comienza cuando quieras.">
              <dl class="datos">
                <div><dt>Ejercicios</dt><dd>{{ r.total }}</dd></div>
                <div><dt>Modalidad</dt><dd><app-status-pill [texto]="modalidad().texto" [tono]="modalidad().tono" /></dd></div>
                @if (r.tiempo_limite_seg) { <div><dt>Tiempo</dt><dd>{{ tiempoLimite() }}</dd></div> }
              </dl>
              @if (r.modalidad === 'simulacro') {
                <p class="nota-metodo">Es un simulacro: el tiempo empieza a correr cuando aprietas «Comenzar» y no se detiene aunque salgas. Al terminar el tiempo, la actividad se finaliza sola con lo que hayas respondido.</p>
              } @else {
                <p class="nota-metodo">Es una actividad libre: no hay límite de tiempo y puedes salir y volver cuando quieras. Tus respuestas se guardan solas.</p>
              }
              <button type="button" class="btn btn-primary comenzar" [disabled]="iniciando()" [attr.aria-busy]="iniciando()" (click)="comenzar()">
                <app-icon name="play" [size]="18" /> {{ iniciando() ? 'Comenzando…' : 'Comenzar' }}
              </button>
            </app-card>
          }
          @case ('en_curso') {
            <app-refuerzo-resolver [refuerzo]="r" (actualizado)="actualizar($event)" (cerrada)="alCerrarse()" />
          }
          @case ('finalizada') {
            <app-refuerzo-resultados [refuerzo]="r" />
          }
        }
      } @else {
        <app-skeleton variante="tile" [cantidad]="3" />
      }
    </div>
  `,
  styles: `
    .aviso { margin: 0 0 var(--space-m); padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-warning); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .generando { display: grid; gap: var(--space-s); margin-bottom: var(--space-s); }
    .titulo { display: flex; align-items: center; gap: var(--space-2xs); margin: 0; font-size: var(--step-1); font-weight: 650; }
    progress { width: 100%; height: 0.5rem; accent-color: var(--color-primary); }
    .tenue { margin: 0; color: var(--color-ink-muted); }
    .datos { display: flex; flex-wrap: wrap; gap: var(--space-l); margin: 0 0 var(--space-s); }
    .datos div { display: grid; gap: var(--space-3xs); }
    .datos dt { color: var(--color-ink-muted); font-size: 0.875rem; }
    .datos dd { margin: 0; font-weight: 650; }
    .acciones { display: flex; justify-content: flex-end; margin-top: var(--space-s); }
    .comenzar { margin-top: var(--space-s); }
  `,
})
export class RefuerzoDetalleComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly api = inject(RefuerzoService);
  private readonly destroyRef = inject(DestroyRef);
  private temporizador: ReturnType<typeof setTimeout> | null = null;
  private readonly id = Number(this.route.snapshot.paramMap.get('id'));

  protected readonly refuerzo = signal<Refuerzo | null>(null);
  protected readonly error = signal(false);
  protected readonly noEncontrado = signal(false);
  protected readonly iniciando = signal(false);
  protected readonly aviso = signal('');

  protected readonly modalidad = computed(() => etiquetar('modalidadRefuerzo', this.refuerzo()?.modalidad));
  protected readonly tiempoLimite = computed(() => formatearTiempo(this.refuerzo()?.tiempo_limite_seg ?? 0));

  constructor() {
    this.cargar();
    this.destroyRef.onDestroy(() => this.temporizador && clearTimeout(this.temporizador));
    // Mientras se crea la actividad o el estudiante la resuelve (puede pensar o escribir en papel un buen rato sin tocar la
    // pantalla), la sesión se mantiene y no se cierra por inactividad.
    const sesion = inject(SesionService);
    effect(onCleanup => {
      const estado = this.refuerzo()?.estado;
      if (estado === 'generando' || estado === 'en_curso') onCleanup(sesion.mantenerActiva());
    });
  }

  protected cargar(): void {
    this.error.set(false);
    this.api.obtener(this.id).subscribe({
      next: r => {
        this.refuerzo.set(r);
        // Mientras se crea, se vuelve a mirar sola; el estudiante puede quedarse o salir.
        if (r.estado === 'generando') this.temporizador = setTimeout(() => this.cargar(), CADA_MS);
      },
      error: (e: HttpErrorResponse) => (e.status === 404 ? this.noEncontrado.set(true) : this.error.set(true)),
    });
  }

  protected comenzar(): void {
    this.iniciando.set(true);
    this.api.iniciar(this.id).subscribe({
      next: r => { this.refuerzo.set(r); this.iniciando.set(false); },
      error: () => { this.iniciando.set(false); this.error.set(true); },
    });
  }

  protected actualizar(r: Refuerzo): void {
    this.refuerzo.set(r);
  }

  /** El servidor cerró la actividad (se acabó el tiempo o ya estaba finalizada): se muestra tal como quedó. */
  protected alCerrarse(): void {
    this.aviso.set('Se terminó el tiempo: tu actividad se finalizó con las respuestas que alcanzaste a guardar.');
    this.cargar();
  }
}
