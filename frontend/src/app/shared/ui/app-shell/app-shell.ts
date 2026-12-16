import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { NavItem, SidebarComponent } from '../../components/sidebar/sidebar';

/** Estructura común de los dos perfiles: menú lateral y contenido. Cambian solo los datos del menú. */
@Component({
  selector: 'app-shell',
  imports: [RouterOutlet, SidebarComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <a class="skip-link" href="#contenido-principal">Saltar al contenido principal</a>
    <div class="shell">
      <app-sidebar [items]="items()" [subtitulo]="subtitulo()" [perfilRuta]="perfilRuta()" />
      <main class="contenido" id="contenido-principal" tabindex="-1">
        <router-outlet />
      </main>
    </div>
  `,
  styles: `
    :host { display: block; }
    .shell { display: flex; min-height: 100dvh; background: var(--color-canvas); }
    .contenido { flex: 1; min-width: 0; }
    .contenido:focus { outline: none; }
    @media (max-width: 48rem) { .shell { display: block; } }
  `,
})
export class AppShellComponent {
  readonly items = input.required<NavItem[]>();
  readonly subtitulo = input.required<string>();
  readonly perfilRuta = input.required<string>();
}
