export interface ReferenciaOA {
  id_oa: number; codigo: string; descripcion: string; id_eje: number; eje: string; nivel: string | null;
  /** Lenguaje cotidiano para estudiantes. */
  nombre_sencillo?: string | null; explicacion_sencilla?: string | null;
}
/** `nota`: qué suele confundir quien duda de esa alternativa incorrecta, escrita por el docente (la ve también el estudiante). */
export interface AlternativaRevision { id_alternativa: number; texto: string; es_correcta: boolean; nota?: string | null; nota_autor?: string | null; }
/** Qué pasó con una pregunta: acertó, se equivocó, la vio sin responder o no la encontró. */
export type EstadoRespuestaOA = 'correcta' | 'incorrecta' | 'sin_responder' | 'no_vista';
export interface ObjetivoExplorable extends ReferenciaOA {
  n_preguntas: number; n_estudiantes: number; n_oportunidades: number; n_correctas: number; logro: number | null;
  /** `tasa_acierto`: acierto del curso en la pregunta, en la población elegida. */
  preguntas: { id_pregunta: number; numero: number; enunciado: string; tasa_acierto?: number | null; n_correctas?: number }[];
  /** `resultados`: id de la pregunta → qué pasó con ella (las claves llegan como texto en el JSON). */
  estudiantes: { id_usuario: number; nombre: string; logro: number; correctas: number; preguntas: number; finalizo: boolean; resultados?: Record<string, EstadoRespuestaOA> }[];
}
export interface ExploracionCurricular {
  id_snapshot: number; calculado_en: string; n_estudiantes: number; umbral: number; nota: string;
  oas: ObjetivoExplorable[];
  estudiantes: EstudiantePrioridad[];
}
export type PrioridadRevision = 'alta' | 'media' | 'sin_prioridad' | 'sin_entrega';
export interface EstudiantePrioridad {
  id_usuario: number; nombre: string; logro: number; finalizo: boolean;
  oas_por_reforzar: number[]; n_oas_por_reforzar: number;
  principales_dificultades: { id_oa: number; codigo: string; eje: string | null; logro: number }[];
  prioridad: PrioridadRevision; motivo: string;
}
export type ClasificacionTransicion = 'sin_cambio' | 'incorrecta_a_correcta' | 'correcta_a_incorrecta' | 'incorrecta_a_incorrecta' | 'indeterminada';
export interface SeleccionResumen { id_alternativa: number; texto: string | null; es_correcta: boolean | null; }
export interface InteraccionPreguntaResumen {
  id_pregunta: number; numero: number; enunciado: string; estado: string | null;
  aperturas: number; selecciones: number;
  primera: SeleccionResumen | null; final: SeleccionResumen | null;
  n_cambios: number | null; clasificacion: ClasificacionTransicion; hay_eventos: boolean;
}
export interface ResumenInteraccionEstudiante {
  id_sesion: number; id_usuario: number; id_participacion: number;
  preguntas: InteraccionPreguntaResumen[]; nota: string;
}
export interface PreguntaExplorable {
  id_pregunta: number; numero: number; enunciado: string; procedencia: string; id_snapshot: number; n_estudiantes: number;
  oas: ReferenciaOA[];
  alternativas: (AlternativaRevision & { n_finales: number; porcentaje: number })[];
  omisiones: { sin_entrega: number; vista_sin_responder: number; no_encontrada: number };
  cambios: { estudiantes_con_cambios: number; determinables: number; sin_telemetria: number; indeterminados: number };
  transiciones: Record<string, number>; transiciones_excluidas: number;
  tiempo: { n_registros: number; promedio: number | null; mediana: number | null }; nota: string;
}

/** Paso a paso de una pregunta: el del docente, un borrador de la IA, o ninguno (`origen` null). */
/** Notas del docente sobre qué suele confundir quien elige cada alternativa incorrecta. */
export interface NotasError {
  id_pregunta: number;
  alternativas: { id_alternativa: number; texto: string; es_correcta: boolean; nota: string | null; autor?: string | null }[];
}

export interface ExplicacionPregunta {
  id_pregunta: number; pasos: string[]; origen: 'docente' | 'ia' | null; version: number | null; fuente: string | null; validada_en: string | null;
}
