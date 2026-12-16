import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { PerfilAlumnoIntereses } from '../../../core/models/ia.model';
import { Usuario } from '../../../core/models/usuario.model';
import { AuthService } from '../../../core/services/auth.service';
import { IaService } from '../../../core/services/ia.service';
import { CardComponent } from '../../../shared/ui/card/card';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { FichaPerfilComponent } from '../../../shared/ui/ficha-perfil/ficha-perfil';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

@Component({
  selector: 'app-alumno-perfil',
  imports: [PageHeaderComponent, FichaPerfilComponent, CardComponent, SkeletonComponent, ErrorStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page estrecha">
      <app-page-header titulo="Mi perfil" subtitulo="Tus datos y los intereses con los que se adaptan las preguntas." />

      @if (errorUsuario()) {
        <app-error-state mensaje="No pudimos cargar los datos de tu perfil." (reintentar)="cargarUsuario()" />
      } @else if (usuario(); as u) {
        <app-ficha-perfil [usuario]="u" />
      } @else {
        <app-skeleton variante="chart" />
      }

      <div class="intereses">
        <app-card titulo="Tus intereses" descripcion="Se usan para adaptar los enunciados de las preguntas a temas que te gustan. Solo puedes verlos aquí.">
          @if (errorIntereses()) {
            <app-error-state mensaje="No pudimos cargar tus intereses." (reintentar)="cargarIntereses()" />
          } @else if (intereses(); as p) {
            @for (c of p.categorias; track c.id_categoria) {
              <section class="categoria">
                <h3>{{ c.nombre_categoria }}</h3>
                <p class="chips">@for (d of c.detalles; track d.id_detalle) { <span class="chip">{{ d.nombre_detalle }}</span> }</p>
              </section>
            } @empty { <p class="vacio">Todavía no tienes intereses registrados.</p> }
          } @else {
            <app-skeleton variante="row" [cantidad]="3" />
          }
        </app-card>
      </div>
    </div>
  `,
  styles: `
    .estrecha { max-width: 48rem; margin-inline: 0; }
    .intereses { margin-top: var(--space-m); }
    .categoria + .categoria { margin-top: var(--space-s); }
    h3 { margin-bottom: var(--space-2xs); font-size: var(--step-0); }
    .chips { display: flex; flex-wrap: wrap; gap: var(--space-2xs); margin: 0; }
    .vacio { margin: 0; color: var(--color-ink-muted); }
  `,
})
export class AlumnoPerfilComponent {
  private readonly auth = inject(AuthService);
  private readonly ia = inject(IaService);

  protected readonly usuario = signal<Usuario | null>(null);
  protected readonly intereses = signal<PerfilAlumnoIntereses | null>(null);
  protected readonly errorUsuario = signal(false);
  protected readonly errorIntereses = signal(false);

  constructor() {
    this.cargarUsuario();
    this.cargarIntereses();
  }

  protected cargarUsuario(): void {
    this.errorUsuario.set(false);
    this.auth.me().subscribe({ next: u => this.usuario.set(u), error: () => this.errorUsuario.set(true) });
  }

  protected cargarIntereses(): void {
    this.errorIntereses.set(false);
    this.ia.getMisIntereses().subscribe({ next: p => this.intereses.set(p), error: () => this.errorIntereses.set(true) });
  }
}
