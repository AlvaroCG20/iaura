/** Actividades de refuerzo que el estudiante genera con IA a pedido y resuelve en la web. */

export type QueReforzar = 'lo_que_necesito' | 'toda_la_actividad' | 'elegir_temas';
export type Dificultad = 'progresiva' | 'igual';
export type ContextoRefuerzo = 'intereses' | 'cotidiano' | 'sin_contexto';
export type TiempoRefuerzo = 'libre' | 'simulacro';
export type EstadoRefuerzo = 'generando' | 'lista' | 'en_curso' | 'finalizada' | 'error';

export interface ConfigRefuerzo {
  que_reforzar: QueReforzar;
  temas: number[];
  cantidad: number;
  dificultad: Dificultad;
  contexto: ContextoRefuerzo;
  tiempo: TiempoRefuerzo;
}

export interface OpcionTema {
  id_oa: number;
  tema: string;
  explicacion: string | null;
  logro: number | null;
  recomendado: boolean;
}

export interface OpcionesRefuerzo {
  id_participacion: number;
  nombre_actividad: string;
  temas: OpcionTema[];
  nivel_estudiante: string | null;
  tiempo_original_seg: number | null;
  tiene_intereses: boolean;
  /** Tamaños que ofrece el servidor: un tercio, dos tercios y el total de preguntas de la actividad. */
  cantidades: number[];
  /** Se están preparando los nombres sencillos de algunos temas: hay que volver a pedir las opciones en unos segundos. */
  nombres_pendientes: boolean;
  cupo_total: number;
  cupo_usado: number;
  cupo_restante: number;
}

export interface RefuerzoResumen {
  id: number;
  nombre: string;
  estado: EstadoRefuerzo;
  modalidad: TiempoRefuerzo;
  cantidad: number;
  creada_en: string;
  finalizada_en: string | null;
  puntaje: number | null;
  total: number;
}

export interface HistorialRefuerzo {
  items: RefuerzoResumen[];
  cupo_total: number;
  cupo_usado: number;
  cupo_restante: number;
}

/** Ejercicio para resolver: no trae la alternativa correcta ni la resolución. */
export interface EjercicioRefuerzo {
  numero: number;
  tema: string | null;
  enunciado: string;
  alternativas: string[];
  respuesta_marcada: number | null;
}

export interface EjercicioResultado {
  numero: number;
  tema: string | null;
  enunciado: string;
  alternativas: { texto: string; es_correcta: boolean }[];
  respuesta_marcada: number | null;
  es_correcta: boolean;
  pasos: string[];
  pregunta_origen: number | null;
  verificado_numericamente: boolean;
}

export interface Refuerzo {
  id: number;
  nombre: string;
  estado: EstadoRefuerzo;
  config: ConfigRefuerzo;
  modalidad: TiempoRefuerzo;
  nivel_estudiante: string | null;
  tiempo_limite_seg: number | null;
  /** Calculado por el servidor desde la hora de término; solo en simulacro en curso. */
  segundos_restantes: number | null;
  creada_en: string;
  iniciada_en: string | null;
  finalizada_en: string | null;
  puntaje: number | null;
  total: number;
  mensaje: string | null;
  ejercicios: EjercicioRefuerzo[] | null;
  resultados: EjercicioResultado[] | null;
}

export interface RefuerzoEstudianteResumen {
  id_usuario: number;
  nombre_usuario: string;
  creadas: number;
  finalizadas: number;
  promedio_pct: number | null;
}

/** Resumen para el docente: solo cifras, nunca las preguntas ni las respuestas. */
export interface RefuerzoDocenteResumen {
  id_sesion: number;
  n_estudiantes: number;
  n_actividades: number;
  n_finalizadas: number;
  promedio_pct: number | null;
  estudiantes: RefuerzoEstudianteResumen[];
}

export const CONFIG_REFUERZO_POR_DEFECTO: ConfigRefuerzo = {
  que_reforzar: 'lo_que_necesito', temas: [], cantidad: 8, dificultad: 'progresiva', contexto: 'cotidiano', tiempo: 'libre',
};
