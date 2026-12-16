import { AlternativaRevision, ReferenciaOA } from './exploracion.model';
import { CursoDocente } from './usuario.model';
// core/models/analitica.model.ts
export interface DesempenoEjeItem {
  id_eje: number;
  nombre_eje: string;
  n_preguntas: number;
  n_correctas: number;
  porcentaje_logro: number;
  nivel_logro: 'Logrado' | 'Medio' | 'Por_Reforzar';
}

export interface DesempenoOAItem {
  id_oa: number;
  codigo_oa: string | null;
  descripcion_oa: string;
  nivel_escolar: string | null;
  n_preguntas: number;
  n_correctas: number;
  porcentaje_logro: number;
  nivel_logro: 'Logrado' | 'Medio' | 'Por_Reforzar';
  /** Lenguaje cotidiano para estudiantes; si falta, se usa la descripción oficial. */
  nombre_sencillo?: string | null;
  explicacion_sencilla?: string | null;
}

/** Gráfico por plantilla de una pregunta (plano con una o dos rectas); el servidor ya verificó los datos con sympy. */
export interface VisualPlanoRectas {
  plantilla: 'plano_rectas';
  rectas: { a: number; b: number; c: number; ecuacion: string }[];
  punto: { x: number; y: number } | null;
  relacion: 'se_cortan' | 'paralelas' | 'coinciden' | null;
  descripcion: string;
}

/** Modelo de área de x² + bx + c = (x + p)(x + q), con p y q enteros positivos ya verificados. */
export interface VisualAreaFactorizacion {
  plantilla: 'area_factorizacion';
  p: number;
  q: number;
  expresion: string;
  descripcion: string;
}

export type VisualPregunta = VisualPlanoRectas | VisualAreaFactorizacion;

export interface RevisionPreguntaItem {
  id_pregunta: number;
  numero_pregunta?: number;
  enunciado: string;
  estado: 'Respondida_Correcta' | 'Respondida_Incorrecta' | 'Descubierta' | 'No_Encontrada';
  id_alternativa_marcada: number | null;
  texto_alternativa_marcada: string | null;
  id_alternativa_correcta: number | null;
  texto_alternativa_correcta: string | null;
  es_correcta: boolean;
  cantidad_aperturas: number;
  cantidad_intentos_respuesta: number;
  alternativas?: AlternativaRevision[];
  objetivos?: ReferenciaOA[];
  procedencia?: string;
  explicacion?: { procedimiento: string; fuente: string; version: number; validada_en: string } | null;
  version_asignada?: { enunciado: string; alternativas: { id_alternativa: number; texto: string }[]; nota: string } | null;
  /** Qué suele confundir quien elige la alternativa incorrecta que se marcó, según el docente; null si no escribió nota. */
  nota_error_elegida?: string | null;
  /** Docente que escribió esa nota (null si es antigua y no tiene autor). */
  nota_error_autor_elegida?: string | null;
  /** Gráfico de la pregunta (solo OA con plantilla y datos verificados); null o ausente si no aplica. */
  visual?: VisualPregunta | null;
}

export interface SeleccionInteraccion {
  id_alternativa: number;
  texto_alternativa: string | null;
  es_correcta: boolean | null;
}

export interface EventoInteraccionItem {
  id_evento: number;
  orden_presentacion: number;
  tipo_evento: 'pregunta_abierta' | 'seleccion_alternativa';
  fecha_registro: string | null;
  segundo_reportado: number | null;
  duracion_segundos: number | null;
  intento_nro_por_pregunta: number | null;
  intento_nro_global: number | null;
  seleccion: SeleccionInteraccion | null;
}

export interface EvidenciaInteraccionPregunta {
  id_sesion: number;
  id_usuario: number;
  id_participacion: number;
  id_pregunta: number;
  eventos: EventoInteraccionItem[];
  primera_seleccion_registrada: SeleccionInteraccion | null;
  seleccion_final_consolidada: SeleccionInteraccion | null;
  cambios_reales: { orden_cambio: number; desde: SeleccionInteraccion; hacia: SeleccionInteraccion }[];
  clasificacion_transicion: 'incorrecta_a_correcta' | 'correcta_a_incorrecta' | 'incorrecta_a_incorrecta' | 'sin_cambio' | 'indeterminada';
  cobertura: {
    total_eventos_registrados: number;
    total_selecciones_registradas: number;
    orden_determinado: boolean;
    evidencia_orden: string | null;
    primera_seleccion_determinable: boolean;
    resultado_consolidado_disponible: boolean;
    cambios_determinables: boolean;
  };
  limitaciones: string[];
}

export interface RecomendacionEstudiante {
  codigo_oa: string | null;
  /** Nombre sencillo del contenido; es lo que se muestra al estudiante en lugar del código. */
  tema?: string | null;
  titulo: string;
  mensaje: string;
  prioridad: 1 | 2 | 3;
}

export interface AnaliticaEstudiante {
  id_resumen: number;
  id_participacion: number;
  id_usuario: number;
  id_sesion: number;
  id_actividad: number;
  nombre_actividad: string;
  nombre_estudiante: string;
  numero_estudiante: string;
  codigo_sesion: string;
  finalizo: boolean;
  puntaje: number;
  total_preguntas: number;
  porcentaje_logro: number;
  nivel_logro_general: 'Logrado' | 'Medio' | 'Por_Reforzar';
  tiempo_total_segundos: number | null;
  total_correctas: number;
  total_incorrectas: number;
  total_descubiertas_sin_responder: number;
  total_no_encontradas: number;
  cobertura_pct: number;
  precision_pct: number;
  desempeno_por_eje: DesempenoEjeItem[];
  desempeno_por_oa: DesempenoOAItem[];
  revision_preguntas: RevisionPreguntaItem[];
  fortalezas_principales: string[];
  aspectos_a_reforzar: string[];
  recomendaciones: RecomendacionEstudiante[];
  comparacion_curso: {
    promedio_curso_logro?: number;
    diferencia?: number;
    posicion_relativa?: string;
  };
  recomendaciones_ia: RecomendacionesIA | null;
  buenas_practicas: IndicadorPractica[];
  es_papel?: boolean;
  calculado_en: string;
  detalle: Record<string, any>;
}

export interface DesempenoCursoEjeItem {
  id_eje: number;
  nombre_eje: string;
  promedio_logro: number;
  desviacion_logro: number;
  n_alumnos: number;
}

export interface DesempenoCursoOAItem {
  id_oa: number;
  codigo_oa: string | null;
  descripcion_oa: string;
  nivel_escolar: string | null;
  promedio_logro: number;
  desviacion_logro: number;
  n_alumnos: number;
}

export interface DesempenoCursoPreguntaItem {
  id_pregunta: number;
  numero_pregunta?: number;
  enunciado: string;
  tasa_acierto_pct: number;
  n_correctas: number;
  n_incorrectas: number;
  n_no_respondidas: number;
  id_distractor_mas_frecuente: number | null;
  texto_distractor_mas_frecuente: string | null;
  promedio_aperturas: number;
  promedio_intentos_respuesta: number;
  /** Cuántos de quienes enviaron eligieron la alternativa incorrecta más frecuente, y la nota del docente sobre ella. */
  n_distractor?: number | null;
  nota_distractor?: string | null;
}

export interface AlumnoPrioridadRevision {
  id_usuario: number;
  nombre_usuario: string;
  numero_estudiante: string;
  porcentaje_logro: number;
  puntaje: number;
  total_preguntas: number;
}

export interface RecomendacionPedagogica {
  titulo: string;
  descripcion: string;
  evidencia_matematica?: string;
  tipo: string;
}

/** Recomendaciones redactadas por IA a partir de resultados reales; siempre se muestran como generadas por IA. */
export interface ObjetivoCitado {
  codigo: string | null;
  nivel: string | null;
  nombre: string;
}

export interface ItemRecomendacionIA {
  tipo: string;
  titulo: string;
  mensaje: string;
  /** Nombres sencillos de los contenidos citados. */
  temas: string[];
  /** Lo mismo con su código y nivel; lo usa el docente, que sí conoce los códigos. */
  objetivos: ObjetivoCitado[];
  /** Solo en recomendaciones generadas antes del lenguaje sencillo. */
  oa_codigos?: string[];
  /** Cómo se dibuja. Ausente en las recomendaciones anteriores al rediseño: se muestran como texto simple. */
  formato?: FormatoRecomendacion | null;
  /** Número de la pregunta de la actividad en que se apoya. */
  ancla?: number | null;
  /** Código de la buena práctica a la que apunta (formato «estrategia»). */
  indicador?: string | null;
  /** Formato «sugerencia_clase». */
  objetivo?: string | null;
  actividad?: string | null;
  comprobacion?: string | null;
  /** Formato «grupo_apoyo» (solo en las del curso): qué comparte el grupo y quiénes lo forman. */
  grupo?: string | null;
  grupo_que?: string | null;
  estudiantes?: { id_usuario: number; nombre_usuario: string }[];
}

export type FormatoRecomendacion = 'error' | 'concepto' | 'estrategia' | 'logro'
  | 'diagnostico' | 'dificultad_comun' | 'grupo_apoyo' | 'sugerencia_clase' | 'revisar_pregunta' | 'logro_curso';

export interface RecomendacionesIA {
  items: ItemRecomendacionIA[];
  generado_en: string;
  modelo: string | null;
  origen: 'ia';
  id_recomendacion?: number | null;
  /** «¿Te ayudó?» del propio estudiante: posición del ítem → sí/no. */
  valoraciones?: Record<number, boolean>;
}

/** Observación sobre cómo se respondió; nunca afecta el logro ni la prioridad. */
export interface IndicadorPractica {
  codigo: string;
  titulo: string;
  detalle: string;
  preguntas: number[];
  n: number;
  base: number;
  /** `atencion` = oportunidad de mejora; `neutro` = informar sin valorar. */
  tono: 'positivo' | 'atencion' | 'neutro';
  /** v2 (opcionales): los indicadores antiguos solo traen `detalle`. */
  tema?: 'revision' | 'ritmo' | 'recorrido' | null;
  /** Curso: `habitos` (qué practicar en clase) o `diseno` (qué revisar de la actividad). */
  bloque?: 'habitos' | 'diseno' | null;
  nivel_evidencia?: string | null;
  que_paso?: string | null;
  que_aprender?: string | null;
  que_hacer?: string | null;
  evidencia?: EvidenciaPractica[];
  /** Ya apareció como oportunidad en la actividad anterior de la misma persona. */
  vista_antes?: boolean;
  actividad_anterior?: string | null;
}

/** Una pregunta del balance de cambios: cómo era la primera respuesta registrada y cómo quedó la final. */
export interface EvidenciaPractica {
  numero: number;
  antes: 'correcta' | 'incorrecta';
  despues: 'correcta' | 'incorrecta';
}

export interface AnaliticaCurso {
  id_snapshot: number;
  id_sesion: number;
  id_actividad: number;
  nombre_actividad: string;
  id_curso_anio: number;
  incluye_no_finalizados: boolean;
  n_matriculados: number;
  n_ingresaron: number;
  n_finalizaron: number;
  n_alumnos_considerados: number;
  tasa_participacion: number;
  total_preguntas: number;
  promedio_puntaje: number;
  promedio_porcentaje_logro: number;
  mediana_porcentaje_logro: number;
  desviacion_estandar_logro: number;
  min_porcentaje_logro: number;
  max_porcentaje_logro: number;
  promedio_tiempo_segundos: number;
  distribucion_logro: {
    bajo_50: number;
    de_50_a_74: number;
    '75_o_mas': number;
  };
  desempeno_por_eje: DesempenoCursoEjeItem[];
  desempeno_por_oa: DesempenoCursoOAItem[];
  analisis_preguntas: DesempenoCursoPreguntaItem[];
  recomendaciones_pedagogicas: RecomendacionPedagogica[];
  alumnos_criticos: AlumnoPrioridadRevision[];
  recomendaciones_ia: RecomendacionesIA | null;
  buenas_practicas: IndicadorPractica[];
  /** Prueba en papel: sin tiempos, recorrido ni cambios de respuesta. */
  es_papel?: boolean;
  calculado_en: string;
  detalle: Record<string, any>;
}

export interface SesionResumenDocente {
  id_sesion: number;
  codigo_sesion: string;
  id_actividad: number;
  nombre_actividad: string;
  id_curso_anio: number;
  nombre_curso: string;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  estado_sesion: 'Programada' | 'En_Curso' | 'Cerrada' | 'Calculando';
  total_matriculados: number;
  total_ingresaron: number;
  total_finalizaron: number;
  promedio_logro_si: number | null;
  promedio_logro_no: number | null;
  tiene_snapshot: boolean;
  /** Tiempo promedio de quienes enviaron la actividad, según el juego (pista; null si no hay datos). */
  tiempo_promedio_minutos?: number | null;
}

/** Una pregunta de la actividad de una sala, con su alternativa correcta (solo para el docente). */
export interface PreguntaActividad {
  numero: number;
  id_pregunta: number;
  enunciado: string;
  objetivos: string[];
  alternativas: { orden: number; texto: string; es_correcta: boolean }[];
}

export interface AlumnoSesionItem {
  id_usuario: number;
  nombre_usuario: string;
  numero_estudiante: string;
  id_participacion: number | null;
  finalizo: boolean;
  fecha_fin: string | null;
  tiempo_total_segundos: number | null;
  puntaje: number | null;
  total_preguntas: number | null;
  porcentaje_logro: number | null;
  nivel_logro: 'Logrado' | 'Medio' | 'Por_Reforzar' | null;
  elegible_modo_no: boolean;
}

/** Un objetivo de aprendizaje de «Tu foco», con el logro del estudiante en sus preguntas. */
export interface ObjetivoFoco {
  id_oa: number;
  codigo: string | null;
  nombre: string;
  explicacion: string | null;
  porcentaje_logro: number;
  n_preguntas: number;
  n_correctas: number;
}

export interface AlumnoDashboardResumen {
  nombre_alumno: string;
  total_actividades_realizadas: number;
  total_resultados_disponibles: number;
  promedio_logro: number | null;
  nivel_logro_general: string | null;
  tiempo_promedio_minutos: number;
  eje_destacado: string | null;
  eje_por_reforzar: string | null;
  fortalezas?: ObjetivoFoco[];
  por_repasar?: ObjetivoFoco[];
  ultimas_actividades: ActividadDashboardItem[];
}

export interface ActividadDashboardItem {
  id_participacion: number;
  nombre_actividad: string;
  id_sesion: number;
  id_actividad: number;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  tiempo_demorado_total_segundos: number | null;
  puntaje_final: number | null;
  total_preguntas_actividad: number | null;
  porcentaje_logro: number | null;
  nivel_logro: string | null;
  resultados_disponibles: boolean;
  sesion_cerrada: boolean;
}

export interface DocenteDashboardResumen {
  nombre_docente: string;
  /** Cursos del año vigente. */
  total_cursos_activos: number;
  /** Solo actividades cerradas dentro del alcance elegido; las abiertas van aparte. */
  total_sesiones_realizadas: number;
  total_sesiones_abiertas?: number;
  /** Cuántas actividades cerradas respaldan el logro promedio y cuántas participaciones evaluadas. */
  n_actividades_en_promedio?: number;
  n_evaluaciones?: number;
  /** A qué se refiere el resumen: un curso (curso_seleccionado) o todos los del año (null). */
  cursos_en_alcance?: number;
  curso_seleccionado?: CursoDocente | null;
  promedio_logro_general: number | null;
  nivel_logro_general: string | null;
  /** Tiempo promedio por entrega en las actividades cerradas del alcance, y cuántas entregas lo respaldan. */
  tiempo_promedio_minutos?: number | null;
  n_tiempos?: number;
  distribucion_logro: {
    bajo_50: number;
    de_50_a_74: number;
    '75_o_mas': number;
  };
  cursos_activos: CursoDocente[];
  ultimas_sesiones: SesionResumenDocente[];
  foco_ultima_actividad: FocoActividad | null;
}

export interface FocoActividad {
  id_sesion: number;
  nombre_actividad: string;
  nombre_curso: string;
  n_estudiantes: number;
  umbral: number;
  oas_a_reforzar: { id_oa: number; codigo: string; descripcion: string; eje: string; logro: number; n_preguntas: number; n_estudiantes: number }[];
  estudiantes_a_revisar: { id_usuario: number; nombre: string; logro: number; prioridad: 'alta' | 'media' | 'sin_entrega'; n_oas_por_reforzar: number; motivo: string }[];
}

export interface ActividadEstudiante {
  id_sesion: number;
  id_participacion: number;
  nombre_actividad: string;
  nombre_curso: string;
  fecha_inicio: string | null;
  finalizo: boolean;
  resultados_disponibles: boolean;
  porcentaje_logro: number | null;
  nivel_logro: 'Logrado' | 'Medio' | 'Por_Reforzar' | null;
}
