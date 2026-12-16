import { TonoEtiqueta } from '../../core/i18n/etiquetas';

/** Mismos umbrales que el backend (`clasificar_nivel_logro`): Logrado ≥ 75, Necesita refuerzo 50–74, Por reforzar < 50. */
export const UMBRAL_LOGRADO = 75;
export const UMBRAL_EN_DESARROLLO = 50;

export function tonoPorLogro(porcentaje: number | null | undefined): TonoEtiqueta {
  if (porcentaje === null || porcentaje === undefined) return 'neutral';
  if (porcentaje >= UMBRAL_LOGRADO) return 'success';
  if (porcentaje >= UMBRAL_EN_DESARROLLO) return 'warning';
  return 'danger';
}

export function limitarPorcentaje(valor: number | null | undefined): number {
  return Math.max(0, Math.min(100, valor ?? 0));
}

/** «3 de 5 preguntas correctas», con el plural bien: «0 de 1 pregunta correcta». */
export function textoAciertos(correctas: number, preguntas: number): string {
  return `${correctas} de ${preguntas} ${preguntas === 1 ? 'pregunta correcta' : 'preguntas correctas'}`;
}

/** Redondea para mostrar sin perder el 0 real: 0 se muestra como "0 %". */
export function formatearPorcentaje(valor: number | null | undefined): string {
  if (valor === null || valor === undefined) return '—';
  return `${Math.round(valor * 10) / 10} %`.replace('.', ',');
}
