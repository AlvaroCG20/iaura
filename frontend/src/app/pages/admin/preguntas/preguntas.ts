import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { OAAdmin, PreguntaFilaAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { MathTextComponent } from '../../../shared/components/math-text/math-text';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

/** Banco de preguntas: buscar, filtrar por OA y abrir el editor. */
@Component({
  selector: 'app-admin-preguntas',
  imports: [FormsModule, RouterLink, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent, MathTextComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Preguntas" subtitulo="El banco de preguntas de la plataforma. Edítalas, duplícalas o crea nuevas.">
        <a acciones class="btn btn-primary" routerLink="/admin/preguntas/nueva">Nueva pregunta</a>
      </app-page-header>

      <div class="filtros">
        <label>Buscar<input class="field" type="search" [ngModel]="q()" (ngModelChange)="q.set($event); cargar()" placeholder="Texto del enunciado" /></label>
        <label>Objetivo (OA)
          <select class="field" [ngModel]="oa()" (ngModelChange)="oa.set($event); cargar()">
            <option [ngValue]="null">Todos</option>
            @for (o of oas(); track o.id_oa) { <option [ngValue]="o.id_oa">{{ o.codigo }} · {{ o.nivel }}</option> }
          </select>
        </label>
        <label>Estado
          <select class="field" [ngModel]="estado()" (ngModelChange)="estado.set($event); cargar()">
            <option value="">Todas</option><option value="activa">Activas</option><option value="inactiva">Desactivadas</option>
          </select>
        </label>
      </div>

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar las preguntas." (reintentar)="cargar()" />
      } @else if (preguntas() === null) {
        <app-skeleton variante="row" [cantidad]="6" />
      } @else if (!preguntas()!.length) {
        <app-empty-state titulo="No hay preguntas para mostrar" descripcion="Prueba con otra búsqueda o crea una nueva." icono="list-checks" />
      } @else {
        <p class="conteo" aria-live="polite">{{ preguntas()!.length }} {{ preguntas()!.length === 1 ? 'pregunta' : 'preguntas' }}</p>
        <div class="tabla-marco">
          <table class="tabla">
            <caption class="sr-only">Banco de preguntas</caption>
            <thead><tr><th scope="col">N.º</th><th scope="col">Enunciado</th><th scope="col">OA</th><th scope="col">Uso</th><th scope="col">Estado</th><th scope="col"><span class="sr-only">Acciones</span></th></tr></thead>
            <tbody>
              @for (p of preguntas(); track p.id_pregunta) {
                <tr>
                  <td class="num">{{ p.id_pregunta }}</td>
                  <td class="enunciado"><app-math-text [text]="resumen(p.enunciado)" /></td>
                  <td>{{ p.oa.join(', ') || '—' }}</td>
                  <td>{{ p.n_actividades }} {{ p.n_actividades === 1 ? 'actividad' : 'actividades' }}@if (p.n_respuestas) { · {{ p.n_respuestas }} respuestas }</td>
                  <td><app-status-pill [texto]="p.activa ? 'Activa' : 'Desactivada'" [tono]="p.activa ? 'success' : 'neutral'" /></td>
                  <td><a class="btn btn-ghost btn-sm" [routerLink]="['/admin/preguntas', p.id_pregunta]">Abrir</a></td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      }
    </div>
  `,
  styles: `
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    .conteo { margin: 0 0 var(--space-2xs); color: var(--color-ink-muted); font-size: var(--step--1); }
    .enunciado { max-width: 34rem; white-space: normal; }
  `,
})
export class AdminPreguntasComponent {
  private readonly api = inject(AdminService);

  protected readonly preguntas = signal<PreguntaFilaAdmin[] | null>(null);
  protected readonly oas = signal<OAAdmin[]>([]);
  protected readonly error = signal(false);
  protected readonly q = signal('');
  protected readonly oa = signal<number | null>(null);
  protected readonly estado = signal('');

  constructor() {
    this.api.oas().subscribe({ next: o => this.oas.set(o), error: () => undefined });
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    const e = this.estado();
    this.api.preguntas({ q: this.q().trim() || undefined, id_oa: this.oa() ?? undefined, activa: e ? e === 'activa' : undefined })
      .subscribe({ next: p => this.preguntas.set(p), error: () => this.error.set(true) });
  }

  protected resumen(texto: string): string {
    return texto.length > 160 ? texto.slice(0, 160).replace(/\$[^$]*$/, '') + '…' : texto;
  }
}
