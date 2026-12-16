import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Usuario } from '../../../core/models/usuario.model';
import { AuthService } from '../../../core/services/auth.service';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { FichaPerfilComponent } from '../../../shared/ui/ficha-perfil/ficha-perfil';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

@Component({
  selector: 'app-docente-perfil',
  imports: [PageHeaderComponent, FichaPerfilComponent, SkeletonComponent, ErrorStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page estrecha">
      <app-page-header titulo="Mi perfil" subtitulo="Tus datos registrados en la plataforma." />
      @if (error()) {
        <app-error-state mensaje="No pudimos cargar tu perfil." (reintentar)="cargar()" />
      } @else if (usuario(); as u) {
        <app-ficha-perfil [usuario]="u" />
      } @else {
        <app-skeleton variante="chart" />
      }
    </div>
  `,
  styles: `.estrecha { max-width: 48rem; margin-inline: 0; }`,
})
export class DocentePerfilComponent {
  private readonly auth = inject(AuthService);
  protected readonly usuario = signal<Usuario | null>(null);
  protected readonly error = signal(false);

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.auth.me().subscribe({
      next: u => this.usuario.set(u),
      error: () => this.error.set(true),
    });
  }
}
