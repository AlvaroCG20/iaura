import { Location } from '@angular/common';
import { inject, Injectable } from '@angular/core';
import { NavigationEnd, NavigationStart, Router } from '@angular/router';

/**
 * Botón «Volver»: retrocede en el historial del navegador cuando la persona llegó aquí navegando dentro de la app;
 * si abrió la página directo (enlace, recarga o pestaña nueva) no hay a dónde retroceder, así que va al apartado superior.
 *
 * Se lleva la «profundidad» de cada entrada del historial dentro de la app (la primera es 0): avanzar la sube, reemplazar
 * la URL la deja igual y el botón atrás/adelante del navegador la restaura. Así nunca se sale de la aplicación por error.
 */
@Injectable({ providedIn: 'root' })
export class NavegacionService {
  private readonly router = inject(Router);
  private readonly location = inject(Location);
  private readonly profundidadPorEntrada = new Map<number, number>();
  private profundidad = 0;
  private pendiente = 0;

  constructor() {
    this.router.events.subscribe(e => {
      if (e instanceof NavigationStart) {
        if (e.navigationTrigger === 'popstate' && e.restoredState) this.pendiente = this.profundidadPorEntrada.get(e.restoredState.navigationId) ?? 0;
        else if (this.profundidadPorEntrada.size === 0) this.pendiente = 0;                           // primera carga
        else this.pendiente = this.router.currentNavigation()?.extras.replaceUrl ? this.profundidad : this.profundidad + 1;
      } else if (e instanceof NavigationEnd) {
        this.profundidad = this.pendiente;
        this.profundidadPorEntrada.set(e.id, this.profundidad);
      }
    });
  }

  get puedeRetroceder(): boolean { return this.profundidad > 0; }

  volver(destinoSuperior: string | unknown[] | null): void {
    if (this.puedeRetroceder) { this.location.back(); return; }
    if (destinoSuperior) void this.router.navigate(typeof destinoSuperior === 'string' ? [destinoSuperior] : destinoSuperior);
  }
}
