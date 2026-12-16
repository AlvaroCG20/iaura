import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';
import { roleGuard } from './core/guards/role.guard';
import { contextualizacionGuard } from './core/guards/contextualizacion.guard';
import { adminGuard } from './core/guards/admin.guard';

const SECCION_POR_TAB: Record<string, string> = {
  resumen: 'resumen',
  oas: 'objetivos',
  alumnos: 'estudiantes',
  preguntas: 'preguntas',
};

export const routes: Routes = [
  // Raíz → login
  { path: '', redirectTo: 'login', pathMatch: 'full' },

  // Login
  {
    path: 'login',
    title: 'Iniciar sesión | IAura',
    loadComponent: () =>
      import('./pages/login/login').then(m => m.LoginComponent),
  },

  // Rutas del Alumno
  {
    path: 'alumno',
    canActivate: [authGuard, roleGuard],
    data: { role: 'Alumno' },
    loadComponent: () =>
      import('./pages/alumno/alumno-shell').then(m => m.AlumnoShellComponent),
    children: [
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
      {
        path: 'dashboard',
        title: 'Inicio | IAura',
        loadComponent: () =>
          import('./pages/alumno/dashboard/dashboard').then(m => m.AlumnoDashboardComponent),
      },
      {
        path: 'actividades',
        title: 'Mis actividades | IAura',
        loadComponent: () =>
          import('./pages/alumno/actividades/actividades').then(m => m.AlumnoActividadesComponent),
      },
      {
        path: 'actividades/:id',
        title: 'Resultados de la actividad | IAura',
        loadComponent: () =>
          import('./pages/alumno/actividad-detalle/actividad-detalle').then(m => m.AlumnoActividadDetalleComponent),
      },
      {
        path: 'refuerzo',
        title: 'Refuerzo | IAura',
        loadComponent: () =>
          import('./pages/alumno/refuerzo/refuerzo-lista').then(m => m.RefuerzoListaComponent),
      },
      {
        path: 'refuerzo/nuevo',
        title: 'Crear actividad de refuerzo | IAura',
        loadComponent: () =>
          import('./pages/alumno/refuerzo/refuerzo-nuevo').then(m => m.RefuerzoNuevoComponent),
      },
      {
        path: 'refuerzo/:id',
        title: 'Actividad de refuerzo | IAura',
        loadComponent: () =>
          import('./pages/alumno/refuerzo/refuerzo-detalle').then(m => m.RefuerzoDetalleComponent),
      },
      {
        path: 'perfil',
        title: 'Mi perfil | IAura',

        loadComponent: () =>
          import('./pages/alumno/perfil/perfil').then(m => m.AlumnoPerfilComponent),
      },
    ],
  },

  // Rutas del Docente
  {
    path: 'docente',
    canActivate: [authGuard, roleGuard],
    data: { role: 'Docente' },
    loadComponent: () =>
      import('./pages/docente/docente-shell').then(m => m.DocenteShellComponent),
    children: [
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
      {
        path: 'dashboard',
        title: 'Inicio | IAura',
        loadComponent: () =>
          import('./pages/docente/dashboard/dashboard').then(m => m.DocenteDashboardComponent),
      },
      {
        path: 'cursos',
        title: 'Mis cursos | IAura',
        loadComponent: () =>
          import('./pages/docente/cursos/cursos').then(m => m.DocenteCursosComponent),
      },
      {
        path: 'cursos/:id',
        title: 'Detalle del curso | IAura',
        loadComponent: () =>
          import('./pages/docente/curso-detalle/curso-detalle').then(m => m.CursoDetalleComponent),
      },
      {
        path: 'actividades',
        title: 'Actividades | IAura',
        loadComponent: () =>
          import('./pages/docente/actividades/actividades').then(m => m.DocenteActividadesComponent),
      },
      {
        path: 'papel',
        title: 'Pruebas en papel | IAura',
        loadComponent: () =>
          import('./pages/docente/pruebas-papel/pruebas-papel').then(m => m.DocentePruebasPapelComponent),
      },
      {
        path: 'papel/:id',
        title: 'Subir respuestas en papel | IAura',
        loadComponent: () =>
          import('./pages/docente/pruebas-papel/prueba-papel-detalle').then(m => m.DocentePruebaPapelDetalleComponent),
      },
      {
        path: 'estudiantes',
        title: 'Estudiantes | IAura',
        loadComponent: () =>
          import('./pages/docente/estudiantes/estudiantes').then(m => m.DocenteEstudiantesComponent),
      },
      {
        path: 'reportes',
        title: 'Reportes | IAura',
        loadComponent: () =>
          import('./pages/docente/reportes/reportes').then(m => m.DocenteReportesComponent),
      },
      {
        path: 'contextualizacion',
        title: 'Contextualización IA | IAura',
        canActivate: [contextualizacionGuard],
        loadComponent: () =>
          import('./pages/docente/contextualizacion/contextualizacion').then(
            m => m.ContextualizacionComponent
          ),
      },
      {
        // La contextualización de una sesión es una sección propia: se puede usar con la actividad abierta, sin resultados.
        path: 'contextualizacion/:id',
        title: 'Contextualización IA | IAura',
        canActivate: [contextualizacionGuard],
        loadComponent: () =>
          import('./pages/docente/contextualizacion/workspace/contextualizacion-workspace').then(
            m => m.ContextualizacionWorkspaceComponent
          ),
      },
      // Enlace anterior, cuando era una pestaña de los resultados.
      { path: 'sesiones/:id/contextualizacion', pathMatch: 'full', redirectTo: '/docente/contextualizacion/:id' },
      {
        path: 'sesiones/:idSesion/alumnos/:idUsuario',
        title: 'Informe del estudiante | IAura',
        loadComponent: () =>
          import('./pages/docente/alumno-reporte/alumno-reporte').then(m => m.DocenteAlumnoReporteComponent),
      },
      {
        path: 'sesiones/:id',
        title: 'Resultados de la actividad | IAura',
        loadComponent: () =>
          import('./pages/docente/actividad-resultados/actividad-resultados').then(m => m.ActividadResultadosComponent),
        children: [
          // Los enlaces anteriores usaban ?tab=; se traducen a la sección equivalente.
          { path: '', pathMatch: 'full', redirectTo: ({ queryParams }) => SECCION_POR_TAB[queryParams['tab']] ?? 'resumen' },
          {
            path: 'resumen',
            loadComponent: () =>
              import('./pages/docente/actividad-resultados/resumen/resumen').then(m => m.ResumenResultadosComponent),
          },
          {
            path: 'objetivos',
            loadComponent: () =>
              import('./pages/docente/actividad-resultados/objetivos/objetivos').then(m => m.ObjetivosResultadosComponent),
          },
          {
            path: 'estudiantes',
            loadComponent: () =>
              import('./pages/docente/actividad-resultados/estudiantes/estudiantes').then(m => m.EstudiantesResultadosComponent),
          },
          {
            path: 'calificaciones',
            loadComponent: () =>
              import('./pages/docente/actividad-resultados/calificaciones/calificaciones').then(m => m.CalificacionesResultadosComponent),
          },
          {
            path: 'preguntas',
            loadComponent: () =>
              import('./pages/docente/actividad-resultados/preguntas/preguntas').then(m => m.PreguntasResultadosComponent),
          },
        ],
      },
      {
        path: 'perfil',
        title: 'Mi perfil | IAura',

        loadComponent: () =>
          import('./pages/docente/perfil/perfil').then(m => m.DocentePerfilComponent),
      },
    ],
  },

  // Panel de administración: solo docentes que el servidor marca como administradores
  {
    path: 'admin',
    canActivate: [authGuard, adminGuard],
    loadComponent: () =>
      import('./pages/admin/admin-shell').then(m => m.AdminShellComponent),
    children: [
      { path: '', redirectTo: 'inicio', pathMatch: 'full' },
      {
        path: 'inicio',
        title: 'Administración | IAura',
        loadComponent: () =>
          import('./pages/admin/inicio/inicio').then(m => m.AdminInicioComponent),
      },
      {
        path: 'usuarios',
        title: 'Usuarios | IAura',
        loadComponent: () =>
          import('./pages/admin/usuarios/usuarios').then(m => m.AdminUsuariosComponent),
      },
      {
        path: 'cursos',
        title: 'Cursos | IAura',
        loadComponent: () =>
          import('./pages/admin/cursos/cursos').then(m => m.AdminCursosComponent),
      },
      {
        path: 'preguntas',
        title: 'Preguntas | IAura',
        loadComponent: () =>
          import('./pages/admin/preguntas/preguntas').then(m => m.AdminPreguntasComponent),
      },
      {
        path: 'preguntas/nueva',
        title: 'Nueva pregunta | IAura',
        loadComponent: () =>
          import('./pages/admin/preguntas/pregunta-editor').then(m => m.AdminPreguntaEditorComponent),
      },
      {
        path: 'preguntas/:id',
        title: 'Pregunta | IAura',
        loadComponent: () =>
          import('./pages/admin/preguntas/pregunta-editor').then(m => m.AdminPreguntaEditorComponent),
      },
      {
        path: 'objetivos',
        title: 'Objetivos y ejes | IAura',
        loadComponent: () =>
          import('./pages/admin/oas/oas').then(m => m.AdminOasComponent),
      },
      {
        path: 'actividades',
        title: 'Actividades | IAura',
        loadComponent: () =>
          import('./pages/admin/actividades/actividades').then(m => m.AdminActividadesComponent),
      },
      {
        path: 'actividades/nueva',
        title: 'Nueva actividad | IAura',
        loadComponent: () =>
          import('./pages/admin/actividades/actividad-editor').then(m => m.AdminActividadEditorComponent),
      },
      {
        path: 'actividades/:id',
        title: 'Actividad | IAura',
        loadComponent: () =>
          import('./pages/admin/actividades/actividad-editor').then(m => m.AdminActividadEditorComponent),
      },
      {
        path: 'salas',
        title: 'Salas | IAura',
        loadComponent: () =>
          import('./pages/admin/salas/salas').then(m => m.AdminSalasComponent),
      },
      {
        path: 'salas/:id',
        title: 'Sala | IAura',
        loadComponent: () =>
          import('./pages/admin/salas/sala-detalle').then(m => m.AdminSalaDetalleComponent),
      },
      {
        path: 'intereses',
        title: 'Intereses | IAura',
        loadComponent: () =>
          import('./pages/admin/intereses/intereses').then(m => m.AdminInteresesComponent),
      },
      {
        path: 'motivacion',
        title: 'Motivación | IAura',
        loadComponent: () =>
          import('./pages/admin/motivacion/motivacion').then(m => m.AdminMotivacionComponent),
      },
      {
        path: 'ingresos',
        title: 'Ingresos | IAura',
        loadComponent: () =>
          import('./pages/admin/ingresos/ingresos').then(m => m.AdminIngresosComponent),
      },
    ],
  },

  // Cualquier ruta desconocida → login
  { path: '**', redirectTo: 'login' },
];
