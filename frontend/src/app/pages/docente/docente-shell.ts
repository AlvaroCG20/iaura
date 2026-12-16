import { Component } from '@angular/core';
import { NavItem } from '../../shared/components/sidebar/sidebar';
import { AppShellComponent } from '../../shared/ui/app-shell/app-shell';

@Component({
  selector: 'app-docente-shell',
  imports: [AppShellComponent],
  template: `<app-shell [items]="items" subtitulo="Espacio docente" perfilRuta="/docente/perfil" />`,
})
export class DocenteShellComponent {
  readonly items: NavItem[] = [
    { etiqueta: 'Inicio', ruta: '/docente/dashboard', icono: 'layout-dashboard' },
    { etiqueta: 'Mis cursos', ruta: '/docente/cursos', icono: 'book-open' },
    { etiqueta: 'Actividades', ruta: '/docente/actividades', icono: 'clipboard-list' },
    { etiqueta: 'Pruebas en papel', ruta: '/docente/papel', icono: 'file-text' },
    { etiqueta: 'Estudiantes', ruta: '/docente/estudiantes', icono: 'users' },
    { etiqueta: 'Reportes', ruta: '/docente/reportes', icono: 'file-bar-chart', insignia: 'Beta' },
    { etiqueta: 'Contextualización', ruta: '/docente/contextualizacion', icono: 'sparkles', soloContextualizador: true },
    { etiqueta: 'Administración', ruta: '/admin', icono: 'settings', soloAdmin: true },
  ];
}
