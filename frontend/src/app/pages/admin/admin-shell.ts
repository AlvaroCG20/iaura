import { Component } from '@angular/core';
import { NavItem } from '../../shared/components/sidebar/sidebar';
import { AppShellComponent } from '../../shared/ui/app-shell/app-shell';

@Component({
  selector: 'app-admin-shell',
  imports: [AppShellComponent],
  template: `<app-shell [items]="items" subtitulo="Administración" perfilRuta="/docente/perfil" />`,
})
export class AdminShellComponent {
  readonly items: NavItem[] = [
    { etiqueta: 'Inicio', ruta: '/admin/inicio', icono: 'layout-dashboard' },
    { etiqueta: 'Usuarios', ruta: '/admin/usuarios', icono: 'users' },
    { etiqueta: 'Cursos', ruta: '/admin/cursos', icono: 'book-open' },
    { etiqueta: 'Preguntas', ruta: '/admin/preguntas', icono: 'list-checks' },
    { etiqueta: 'Objetivos y ejes', ruta: '/admin/objetivos', icono: 'target' },
    { etiqueta: 'Actividades', ruta: '/admin/actividades', icono: 'clipboard-list' },
    { etiqueta: 'Salas', ruta: '/admin/salas', icono: 'play' },
    { etiqueta: 'Intereses', ruta: '/admin/intereses', icono: 'lightbulb' },
    { etiqueta: 'Motivación', ruta: '/admin/motivacion', icono: 'file-bar-chart' },
    { etiqueta: 'Ingresos', ruta: '/admin/ingresos', icono: 'clock' },
    { etiqueta: 'Volver al espacio docente', ruta: '/docente/dashboard', icono: 'arrow-left' },
  ];
}
