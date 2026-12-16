import { Component, inject } from '@angular/core';
import { NavigationEnd, Router, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';
import { SesionService } from './core/services/sesion.service';
import { AvisoInactividadComponent } from './shared/components/aviso-inactividad/aviso-inactividad';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, AvisoInactividadComponent],
  template: `<router-outlet /><app-aviso-inactividad />`,
  styles: [`
    :host { display: block; }
  `],
})
export class App {
  private readonly router = inject(Router);
  private lastPath = '';

  constructor() {
    // Arranca el control de la sesión: renovación mientras hay actividad y cierre por inactividad.
    inject(SesionService);
    this.router.events.pipe(filter(event => event instanceof NavigationEnd)).subscribe(event => {
      const path = event.urlAfterRedirects.split('?')[0].split('#')[0];
      if (path === this.lastPath) return;
      this.lastPath = path;
      requestAnimationFrame(() => {
        const heading = document.querySelector<HTMLElement>('main h1, h1');
        if (!heading) return;
        heading.tabIndex = -1;
        heading.focus({ preventScroll: true });
      });
    });
  }
}
