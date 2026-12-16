import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CursoDocente } from '../../../core/models/usuario.model';
import { DocenteService } from '../../../core/services/docente.service';
import { EmptyStateComponent } from '../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { IconComponent } from '../../../shared/ui/icon/icon';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

@Component({
  selector: 'app-docente-cursos',
  imports: [RouterLink, PageHeaderComponent, SkeletonComponent, ErrorStateComponent, EmptyStateComponent, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Mis cursos" subtitulo="Elige un curso para ver sus actividades y estudiantes." />
      @if (error()) {
        <app-error-state mensaje="No pudimos cargar tus cursos." (reintentar)="cargar()" />
      } @else if (cursos() === null) {
        <div class="rejilla"><app-skeleton variante="tile" [cantidad]="3" /></div>
      } @else if (cursos()!.length === 0) {
        <app-empty-state titulo="Aún no tienes cursos asignados" descripcion="Cuando se te asigne un curso aparecerá aquí." icono="book-open" />
      } @else {
        <ul class="rejilla">
          @for (c of cursos(); track c.id_curso_anio) {
            <li>
              <a class="curso" [routerLink]="['/docente/cursos', c.id_curso_anio]">
                <span class="icono"><app-icon name="graduation-cap" [size]="22" /></span>
                <span class="nombre">{{ c.nombre_curso }}</span>
                <span class="detalle">{{ c.asignatura ?? 'Curso' }} · {{ c.anio }}</span>
                <span class="chip num">{{ c.total_alumnos }} {{ c.total_alumnos === 1 ? 'estudiante' : 'estudiantes' }}</span>
                <span class="ir">Ver curso <app-icon name="arrow-right" [size]="16" /></span>
              </a>
            </li>
          }
        </ul>
      }
    </div>
  `,
  styles: `
    .rejilla { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(17rem, 100%), 1fr)); gap: var(--space-m); margin: 0; padding: 0; list-style: none; }
    .curso { display: grid; gap: var(--space-2xs); justify-items: start; height: 100%; padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); box-shadow: var(--shadow-sm); color: inherit; text-decoration: none; transition: box-shadow var(--dur) var(--ease), border-color var(--dur) var(--ease), transform var(--dur) var(--ease); }
    .curso:hover { border-color: var(--color-primary); box-shadow: var(--shadow-md); transform: translateY(-2px); }
    .icono { display: grid; place-items: center; width: 2.75rem; height: 2.75rem; border-radius: var(--radius-control); background: var(--color-primary-soft); color: var(--color-primary); }
    .nombre { font-size: var(--step-1); font-weight: 650; }
    .detalle { color: var(--color-ink-muted); }
    .ir { display: inline-flex; align-items: center; gap: var(--space-3xs); margin-top: var(--space-xs); color: var(--color-primary); font-weight: 600; }
    @media (prefers-reduced-motion: reduce) { .curso:hover { transform: none; } }
  `,
})
export class DocenteCursosComponent {
  private readonly docente = inject(DocenteService);
  protected readonly cursos = signal<CursoDocente[] | null>(null);
  protected readonly error = signal(false);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.docente.getCursos().subscribe({
      next: c => this.cursos.set(c),
      error: () => this.error.set(true),
    });
  }
}
