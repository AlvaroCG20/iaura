/**
 * Textos en español natural para los valores internos que entrega el backend.
 * Ninguna pantalla debe mostrar un valor crudo como "En_Curso" o "Por_Reforzar".
 */
export type TonoEtiqueta = 'neutral' | 'primary' | 'success' | 'warning' | 'danger';

export interface Etiqueta {
  texto: string;
  tono: TonoEtiqueta;
}

const ESTADO_SESION: Record<string, Etiqueta> = {
  Programada: { texto: 'Programada', tono: 'neutral' },
  En_Curso: { texto: 'En curso', tono: 'primary' },
  Calculando: { texto: 'Procesando resultados', tono: 'warning' },
  Cerrada: { texto: 'Cerrada', tono: 'neutral' },
};

const NIVEL_LOGRO: Record<string, Etiqueta> = {
  Logrado: { texto: 'Logrado', tono: 'success' },
  Medio: { texto: 'Necesita refuerzo', tono: 'warning' },
  Por_Reforzar: { texto: 'Por reforzar', tono: 'danger' },
};

const ESTADO_PREGUNTA: Record<string, Etiqueta> = {
  Respondida: { texto: 'Respondida', tono: 'neutral' },
  Respondida_Correcta: { texto: 'Correcta', tono: 'success' },
  Respondida_Incorrecta: { texto: 'Incorrecta', tono: 'danger' },
  Descubierta: { texto: 'Vista sin responder', tono: 'warning' },
  No_Encontrada: { texto: 'No encontrada', tono: 'neutral' },
  Sin_Entrega: { texto: 'Sin entrega', tono: 'neutral' },
};

const ESTADO_PLANTILLA: Record<string, Etiqueta> = {
  aprobada: { texto: 'Aprobada', tono: 'success' },
  generada: { texto: 'Por revisar', tono: 'primary' },
  rechazada: { texto: 'Rechazada', tono: 'danger' },
  fallida: { texto: 'No se pudo generar', tono: 'warning' },
};

const PRIORIDAD_REVISION: Record<string, Etiqueta> = {
  alta: { texto: 'Prioridad de revisión alta', tono: 'danger' },
  media: { texto: 'Necesita refuerzo', tono: 'warning' },
  sin_prioridad: { texto: 'Desempeño satisfactorio', tono: 'success' },
  sin_entrega: { texto: 'Sin entrega final', tono: 'neutral' },
};

const ESTADO_REFUERZO: Record<string, Etiqueta> = {
  generando: { texto: 'Creándose…', tono: 'warning' },
  lista: { texto: 'Lista para empezar', tono: 'primary' },
  en_curso: { texto: 'En curso', tono: 'primary' },
  finalizada: { texto: 'Finalizada', tono: 'success' },
  error: { texto: 'No se pudo crear', tono: 'neutral' },
};

const MODALIDAD_REFUERZO: Record<string, Etiqueta> = {
  libre: { texto: 'Libre', tono: 'neutral' },
  simulacro: { texto: 'Simulacro', tono: 'primary' },
};

/** Tipos de recomendación que redacta la IA para un estudiante. */
const RECOMENDACION_ESTUDIANTE: Record<string, Etiqueta> = {
  refuerzo: { texto: 'Para reforzar', tono: 'warning' },
  practica: { texto: 'Para practicar', tono: 'primary' },
  habito: { texto: 'Al responder', tono: 'success' },
};

/** Tipos de recomendación que redacta la IA para el docente sobre el curso. */
const RECOMENDACION_CURSO: Record<string, Etiqueta> = {
  refuerzo: { texto: 'Para reforzar en clase', tono: 'warning' },
  practica: { texto: 'Preguntas a revisar', tono: 'primary' },
  evaluacion: { texto: 'Próxima evaluación', tono: 'success' },
};

export const TABLAS_ETIQUETAS = {
  sesion: ESTADO_SESION,
  nivel: NIVEL_LOGRO,
  pregunta: ESTADO_PREGUNTA,
  plantilla: ESTADO_PLANTILLA,
  prioridad: PRIORIDAD_REVISION,
  recomendacionEstudiante: RECOMENDACION_ESTUDIANTE,
  recomendacionCurso: RECOMENDACION_CURSO,
  refuerzo: ESTADO_REFUERZO,
  modalidadRefuerzo: MODALIDAD_REFUERZO,
} as const;

export type TipoEtiqueta = keyof typeof TABLAS_ETIQUETAS;

/** Devuelve la etiqueta legible; si el valor es desconocido lo humaniza en lugar de mostrar guiones bajos. */
export function etiquetar(tipo: TipoEtiqueta, valor: string | null | undefined): Etiqueta {
  if (!valor) return { texto: 'Sin dato', tono: 'neutral' };
  const conocida = TABLAS_ETIQUETAS[tipo][valor];
  if (conocida) return conocida;
  const legible = valor.replaceAll('_', ' ').toLowerCase();
  return { texto: legible.charAt(0).toUpperCase() + legible.slice(1), tono: 'neutral' };
}

/** Rótulo de una nota que un docente dejó en una alternativa. Puede haber más de un docente por actividad: se dice quién. */
export function rotuloNotaDocente(autor?: string | null): string {
  return autor ? `Nota escrita por el profesor ${autor}` : 'Nota escrita por un profesor';
}
