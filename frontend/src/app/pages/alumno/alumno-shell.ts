import { Component } from '@angular/core';
import { NavItem } from '../../shared/components/sidebar/sidebar';
import { AppShellComponent } from '../../shared/ui/app-shell/app-shell';

@Component({
  selector: 'app-alumno-shell',
  imports: [AppShellComponent],
  template: `<app-shell [items]="items" subtitulo="Espacio estudiante" perfilRuta="/alumno/perfil" />`,
})
export class AlumnoShellComponent {
  readonly items: NavItem[] = [
    { etiqueta: 'Inicio', ruta: '/alumno/dashboard', icono: 'layout-dashboard' },
    { etiqueta: 'Mis actividades', ruta: '/alumno/actividades', icono: 'clipboard-list' },
    { etiqueta: 'Refuerzo', ruta: '/alumno/refuerzo', icono: 'dumbbell' },
  ];
}
