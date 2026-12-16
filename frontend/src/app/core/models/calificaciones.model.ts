/** Calificaciones (nota chilena 1,0 a 7,0) de una actividad cerrada. Solo las ve el docente. */

export interface EscalaNotas {
  exigencia: number;
  nota_min: number;
  nota_aprob: number;
  nota_max: number;
  decimales: 1 | 2;
}

export interface FilaCalificacion {
  id_usuario: number;
  nombre: string;
  numero_estudiante: string;
  finalizo: boolean;
  porcentaje_logro: number | null;
  nota_calculada: number | null;
  nota: number | null;
  ajustada: boolean;
  motivo_ajuste: string | null;
  aprobado: boolean | null;
}

export interface ResumenCalificaciones {
  n_con_nota: number;
  n_sin_nota: number;
  promedio: number | null;
  mediana: number | null;
  maxima: number | null;
  minima: number | null;
  pct_aprobados: number | null;
  distribucion: { rango: string; cantidad: number }[];
}

export interface Calificaciones {
  id_sesion: number;
  actividad: string | null;
  escala: EscalaNotas;
  es_escala_por_defecto: boolean;
  filas: FilaCalificacion[];
  resumen: ResumenCalificaciones;
}

export const ESCALA_POR_DEFECTO: EscalaNotas = { exigencia: 60, nota_min: 1, nota_aprob: 4, nota_max: 7, decimales: 1 };

/** Nota con coma decimal y los decimales de la escala («5,5», «4,00»). */
export function formatearNota(nota: number | null | undefined, decimales = 1): string {
  return nota === null || nota === undefined ? '—' : nota.toLocaleString('es-CL', { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
}
