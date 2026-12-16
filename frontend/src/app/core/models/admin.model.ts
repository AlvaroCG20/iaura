export interface ResumenAdmin {
  docentes: number;
  estudiantes: number;
  inactivos: number;
  cursos: number;
  preguntas: number;
  actividades: number;
  sesiones_activas: number;
  sesiones_total: number;
}

export interface AuditoriaAdmin {
  id: number;
  fecha: string;
  quien: string | null;
  accion: string;
  objetivo: string | null;
  detalle: Record<string, unknown> | null;
}

export interface UsuarioAdmin {
  id_usuario: number;
  numero_estudiante: string;
  nombre_usuario: string;
  email: string | null;
  rol: string | null;
  activo: boolean;
  es_admin: boolean;
  puede_usar_ia: boolean;
  cursos: string[];
}

export interface FiltrosUsuarios {
  q?: string;
  rol?: string;
  activo?: boolean;
  id_curso_anio?: number;
}

export interface UsuarioNuevo {
  numero_estudiante: string;
  nombre_usuario: string;
  rol: 'Docente' | 'Alumno';
  email?: string | null;
  clave?: string | null;
  id_curso_anio?: number | null;
}

export interface UsuarioActualizacion {
  nombre_usuario?: string;
  email?: string | null;
  activo?: boolean;
  es_admin?: boolean;
  puede_usar_ia?: boolean;
}

export interface ClaveEntregada {
  numero_estudiante: string;
  nombre: string;
  clave: string;
  /** Solo cuando viene de la plantilla de estudiantes: el curso en que quedó matriculado. */
  curso?: string | null;
}

/** Una fila de la plantilla de estudiantes (vista previa o ya importada). */
export interface FilaPlantillaEstudiante {
  linea: number;
  numero: string;
  nombre: string;
  curso: string | null;
  id_curso_anio: number | null;
  estado: 'nuevo' | 'existente' | 'error';
  errores: string[];
  avisos: string[];
}

export interface ResultadoPlantillaEstudiantes {
  aplicado: boolean;
  resumen: { nuevos: number; existentes: number; con_error: number; con_aviso: number };
  filas: FilaPlantillaEstudiante[];
  claves: ClaveEntregada[];
  cursos_disponibles: string[];
}

export interface ResultadoImportacion {
  creados: ClaveEntregada[];
  existentes: string[];
  errores: { linea: number; motivo: string }[];
}

export interface DocenteCurso { id_usuario: number; nombre_usuario: string }

export interface CursoAdmin {
  id_curso_anio: number;
  nombre: string;
  anio: number;
  institucion: string | null;
  n_estudiantes: number;
  docentes: DocenteCurso[];
}

export interface EstudianteCurso {
  id_usuario: number;
  numero_estudiante: string;
  nombre_usuario: string;
  activo: boolean;
}

export interface CursoDetalle extends CursoAdmin { estudiantes: EstudianteCurso[] }

export interface CursoNuevo {
  nombre: string;
  anio: number;
  institucion?: string | null;
  ciudad?: string | null;
  id_docente?: number | null;
}

export interface ResultadoMatricula { matriculados: number; sin_cambios: number; no_encontrados: string[] }

// ---- preguntas, OA y ejes
export interface PreguntaFilaAdmin {
  id_pregunta: number;
  enunciado: string;
  dificultad: string | null;
  activa: boolean;
  oa: string[];
  n_actividades: number;
  n_respuestas: number;
}

export interface AlternativaAdmin {
  id_alternativa: number;
  texto: string;
  es_correcta: boolean;
  orden: number | null;
  nota_error: string | null;
  nota_error_autor: string | null;
}

export interface UsoPregunta {
  actividades: number;
  partidas: number;
  analitica: number;
  contextualizaciones: number;
  estructura_bloqueada: boolean;
  se_puede_borrar: boolean;
}

export interface PreguntaDetalleAdmin {
  id_pregunta: number;
  enunciado: string;
  tipo: string | null;
  dificultad: string | null;
  activa: boolean;
  oa: string[];
  ids_oa: number[];
  alternativas: AlternativaAdmin[];
  explicacion: string | null;
  uso: UsoPregunta;
}

export interface AlternativaEnvio {
  id_alternativa?: number | null;
  texto: string;
  es_correcta: boolean;
  nota_error?: string | null;
}

export interface PreguntaEnvio {
  enunciado: string;
  dificultad: string | null;
  ids_oa: number[];
  alternativas: AlternativaEnvio[];
  explicacion: string | null;
  activa: boolean;
}

export interface EjeAdmin { id_eje: number; nombre: string; descripcion: string | null; nivel: string | null; asignatura: string | null; n_oa: number }

export interface OAAdmin {
  id_oa: number;
  codigo: string | null;
  descripcion: string;
  nivel: string | null;
  asignatura: string | null;
  id_eje: number;
  eje: string;
  nombre_sencillo: string | null;
  explicacion_sencilla: string | null;
  n_preguntas: number;
}

export interface OANuevo {
  codigo: string;
  descripcion: string;
  id_eje: number;
  nivel?: string | null;
  asignatura?: string | null;
  nombre_sencillo?: string | null;
  explicacion_sencilla?: string | null;
}

// ---- actividades, salas e intereses
export interface ActividadFilaAdmin {
  id_actividad: number;
  nombre: string;
  descripcion: string | null;
  tiempo_limite: number | null;
  max_intentos: number | null;
  n_preguntas: number;
  n_salas: number;
  n_participaciones: number;
  preguntas_bloqueadas: boolean;
  se_puede_borrar: boolean;
}

export interface ActividadDetalleAdmin extends ActividadFilaAdmin {
  preguntas: { id_pregunta: number; orden: number; enunciado: string }[];
}

export interface ActividadEnvio {
  nombre: string;
  descripcion: string | null;
  tiempo_limite: number | null;
  max_intentos: number | null;
  ids_preguntas: number[];
}

export type EstadoSala = 'programada' | 'activa' | 'cerrada';

export interface SalaFilaAdmin {
  id_sesion: number;
  codigo: string;
  id_actividad: number | null;
  actividad: string | null;
  id_curso_anio: number;
  curso: string | null;
  id_docente: number | null;
  docente: string | null;
  grupo_exp: string | null;
  estado: EstadoSala;
  inicio_chile: string | null;
  fin_chile: string | null;
  n_participantes: number;
  n_finalizaron: number;
}

export interface ParticipanteSalaAdmin {
  id_usuario: number;
  numero_estudiante: string;
  nombre: string;
  finalizo: boolean;
  descubiertas: number | null;
  total_preguntas: number | null;
  correctas: number | null;
}

export interface PreparacionSala {
  preguntas: number;
  matriculados: number;
  con_intereses: number;
  plantillas_aprobadas: number;
  asignaciones: number;
  grupo_exp: string | null;
  requiere_plantillas: boolean;
  estado: EstadoSala;
}

/** Quiénes pueden ver la sala: sin lista, todos los docentes del curso; con lista, solo los elegidos. */
export interface AccesoSala {
  restringida: boolean;
  ids_docentes: number[];
  docentes_curso: { id_usuario: number; nombre: string; es_responsable: boolean }[];
}

export interface SalaDetalleAdmin extends SalaFilaAdmin {
  participantes: ParticipanteSalaAdmin[];
  preparacion: PreparacionSala;
  acceso?: AccesoSala | null;
}

/** Una fila de la importación de respuestas en papel (vista previa o ya importada). */
export interface FilaPapel {
  linea: number; numero: string; nombre: string | null;
  estado: 'nuevo' | 'reemplaza' | 'sin_respuestas' | 'error';
  errores: string[]; avisos: string[]; correctas: number | null; en_blanco: number | null; total: number;
}
export interface ResultadoPapel {
  aplicado: boolean;
  resumen: { nuevos: number; reemplazos: number; sin_respuestas: number; con_error: number };
  filas: FilaPapel[];
  n_preguntas: number;
  /** Solo en la importación de la docente: ya se calcularon los resultados de la prueba. */
  resultados_listos?: boolean;
}

export interface SalaNueva {
  id_actividad: number;
  id_curso_anio: number;
  id_docente?: number | null;
  grupo_exp?: string | null;
  ahora_horas?: number | null;
  inicio?: string | null;
  fin?: string | null;
}

export interface GustoAdmin { id_detalle: number; nombre_detalle: string; tipo_detalle: string | null; articulo: string | null; genero: string | null; en_uso: boolean }
export interface CategoriaInteresAdmin { id_categoria: number; nombre: string; descripcion: string | null; n_perfiles: number; detalles: GustoAdmin[] }
/** Lo que el estudiante contestó dentro de un gusto: su favorito (personaje, equipo, elemento) y lo que más le gusta hacer. */
export interface DetalleGustoAdmin { id_detalle: number; favorito: string | null; preferencia: string | null }
export interface PerfilInteresAdmin { id_categoria: number; categoria?: string; ids_detalle: number[]; detalles?: DetalleGustoAdmin[] }
/** Resultado (o vista previa) de importar la plantilla de intereses. */
export interface CambioPlantilla { categoria: string; gusto: string; gusto_nuevo: boolean; parecido_a: string | null; favorito: string | null; preferencia: string | null }
export interface FilaPlantilla { linea: number; numero: string; estudiante: string | null; cambios: CambioPlantilla[]; errores: string[] }
export interface ResultadoPlantillaIntereses {
  aplicado: boolean;
  filas: FilaPlantilla[];
  resumen: { estudiantes: number; gustos_nuevos: number; con_error: number; con_aviso: number };
}
export interface ResultadoImportarPerfiles { gustos_agregados: number; errores: { linea: number; motivo: string }[] }

// ------------------------------------------------------------------ cuestionarios de motivación
export type InstrumentoMotivacion = 'MMQ' | 'KIM';

export interface FilaMotivacion {
  linea: number; numero: string; nombre: string | null;
  estado: 'nuevo' | 'reemplaza' | 'sin_respuestas' | 'error';
  errores: string[]; avisos: string[]; puntajes: Record<string, number | null> | null;
}
export interface ResultadoMotivacion {
  aplicado: boolean;
  resumen: { nuevos: number; reemplazos: number; sin_respuestas: number; con_error: number };
  filas: FilaMotivacion[];
}

export interface FiabilidadFactor { factor: string; clave: string; k: number; n: number; alfa: number | null; calificacion: string }
export interface DescriptivoFactor {
  instrumento: InstrumentoMotivacion; factor: string; clave: string; grupo: 'Papel' | 'Juego';
  n: number; media: number | null; de: number | null; mediana: number | null; pct_4_5: number | null;
}
export interface ComparacionFactor {
  factor: string; clave: string; negativo: boolean; n_a: number; n_b: number; media_a: number | null; media_b: number | null;
  diferencia: number | null; t: number | null; gl: number | null; p: number | null; d: number | null; interpretacion: string;
}
export interface AnalisisMotivacion {
  instrumentos: Record<InstrumentoMotivacion, string>;
  calidad: { grupos: Record<'Papel' | 'Juego', { con_kim: number; con_mmq: number; con_ambos: number; con_logro: number }>; sin_grupo: number };
  fiabilidad: Record<InstrumentoMotivacion, FiabilidadFactor[]>;
  descriptivos: DescriptivoFactor[];
  comparaciones: Record<InstrumentoMotivacion, ComparacionFactor[]>;
  notas: string[];
  alfa_nivel: number;
}

/** Ingresos a la plataforma (web y juego) que ve el administrador. */
export interface PersonaIngresos {
  id_usuario: number;
  nombre: string;
  numero_estudiante: string;
  rol: string;
  ingresos: number;
  ultimo: string | null;
  canal: string | null;
  dispositivo: string | null;
}

export interface IngresoReciente {
  id: number;
  fecha: string;
  nombre: string;
  numero_estudiante: string;
  rol: string;
  canal: string;
  dispositivo: string;
}

export interface ConteoIngresos { etiqueta: string; cantidad: number }

export interface IngresosAdmin {
  total: number;
  personas_que_entraron: number;
  personas_sin_ingreso: number;
  por_dispositivo: ConteoIngresos[];
  por_canal: ConteoIngresos[];
  personas: PersonaIngresos[];
  recientes: IngresoReciente[];
}

export interface FiltrosIngresos { dias: number; canal: '' | 'web' | 'juego'; rol: '' | 'Alumno' | 'Docente'; q: string }
