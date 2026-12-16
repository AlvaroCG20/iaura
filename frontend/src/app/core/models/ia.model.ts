// core/models/ia.model.ts
export interface DetalleInteresItem {
  id_detalle: number;
  nombre_detalle: string;
  tipo_detalle?: string;
  articulo?: string;
  genero?: string;
}

export interface CategoriaInteresItem {
  id_categoria: number;
  nombre_categoria: string;
  detalles: DetalleInteresItem[];
}

export interface PerfilAlumnoIntereses {
  id_usuario: number;
  nombre_usuario: string;
  numero_estudiante: string;
  categorias: CategoriaInteresItem[];
}

export interface AlternativaCtxItem {
  id_alternativa: number;
  texto_original: string;
  texto_ctx: string;
  orden?: number;
}

export interface ContextualizacionItem {
  id_contextualizacion: number;
  id_actividad: number;
  id_pregunta: number;
  numero_pregunta?: number;
  enunciado_original: string;
  id_categoria: number | null;
  nombre_categoria: string;
  tipo_detalle?: string;
  enunciado_plantilla: string;
  enunciado_ejemplo_renderizado: string;
  estado: 'generada' | 'aprobada' | 'rechazada' | 'fallida';
  es_contextualizable: boolean;
  motivo_rechazo?: string;
  modelo_usado?: string;
  tokens_usados?: number;
  alternativas: AlternativaCtxItem[];
  fecha_creacion?: string;
}

export interface AlternativaBase {
  id_alternativa: number;
  texto: string;
  es_correcta: boolean;
  orden?: number | null;
}

export interface OABase {
  id_oa: number;
  codigo?: string | null;
  eje?: string | null;
}

/** Pregunta original de la actividad: la que se contextualiza. Existe antes de generar cualquier plantilla. */
export interface PreguntaBase {
  id_pregunta: number;
  numero_pregunta: number;
  enunciado: string;
  alternativas: AlternativaBase[];
  oas: OABase[];
  n_plantillas: number;
  n_aprobadas: number;
}

export interface AlternativaEstudiante {
  id_alternativa: number;
  texto: string;
  es_correcta: boolean;
  orden?: number | null;
}

/** Una pregunta tal como la recibe un estudiante: contextualizada para él o, si no, la versión base. */
export interface PreguntaEstudiante {
  id_pregunta: number;
  numero_pregunta: number;
  contextualizada: boolean;
  categoria?: string | null;
  interes?: string | null;
  enunciado: string;
  enunciado_original: string;
  alternativas: AlternativaEstudiante[];
}

export interface PreguntasEstudiante {
  id_sesion: number;
  id_usuario: number;
  nombre_usuario: string;
  es_grupo_experimental: boolean;
  /** Preguntas con versión contextualizada ya calculada para este estudiante, se entregue o no. */
  contextualizadas_disponibles: number;
  preguntas: PreguntaEstudiante[];
}

export interface ContextualizacionesSesionResponse {
  id_sesion: number;
  id_actividad: number;
  codigo_sesion: string;
  nombre_actividad?: string;
  nombre_curso?: string | null;
  /** La sesión ya terminó: la contextualización queda de solo lectura. */
  sesion_cerrada?: boolean;
  grupo_exp?: string;
  es_grupo_experimental: boolean;
  total_plantillas: number;
  total_aprobadas: number;
  total_generadas: number;
  total_fallidas: number;
  preguntas_base?: PreguntaBase[];
  plantillas: ContextualizacionItem[];
}

export interface EstadoRecomendaciones {
  id_trabajo: number;
  id_sesion: number;
  estado: 'en_progreso' | 'completado' | 'error';
  mensaje: string | null;
  total: number;
  procesados: number;
  fallidos: number;
  tiempo_inicio: string;
  tiempo_fin: string | null;
}

export interface EstadoTrabajoContextualizacion {
  id_trabajo: number;
  id_sesion: number;
  id_actividad: number;
  estado: 'en_progreso' | 'completado' | 'error' | 'cancelado';
  etapa: 'analizando_intereses' | 'generando_plantillas' | 'asignando_alumnos' | 'finalizado';
  mensaje: string | null;
  total_preguntas: number;
  preguntas_procesadas: number;
  pregunta_actual_num: number | null;
  total_plantillas_esperadas: number;
  plantillas_listas: number;
  plantillas_fallidas: number;
  asignaciones_creadas: number;
  porcentaje_avance: number;
  segundos_transcurridos: number;
  segundos_estimados_restantes: number | null;
  error_detalle?: string | null;
}
