// core/models/usuario.model.ts
export interface Rol {
  id_rol: number;
  nombre: string;
}

export interface Usuario {
  id_usuario: number;
  numero_estudiante: string;
  nombre_usuario: string;
  email: string | null;
  activo: boolean;
  rol: Rol | null;
  /** Lo decide el servidor (`IA_DOCENTE_ID`): único docente autorizado a usar la IA. */
  puede_usar_ia?: boolean;
  /** Lo decide el servidor: puede entrar al panel de administración. */
  es_admin?: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface ActividadRealizada {
  id_participacion: number;
  nombre_actividad: string;
  id_actividad?: number;
  id_sesion: number;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  tiempo_demorado_total_segundos?: number | null;
  puntaje_final?: number | null;
  total_preguntas_actividad?: number | null;
  porcentaje_logro?: number | null;
  nivel_logro?: 'Logrado' | 'Medio' | 'Por_Reforzar' | null;

  resultados_disponibles?: boolean;
  sesion_cerrada?: boolean;
  /** false: entró pero no envió la actividad (no cuenta en resultados). */
  enviada?: boolean;
}


export interface CursoDocente {
  id_curso_anio: number;
  nombre_curso: string;
  anio: number;
  asignatura: string | null;
  total_alumnos: number;
}

export interface AlumnoEnCurso {
  id_usuario: number;
  nombre_usuario: string;
  numero_estudiante: string;
}
