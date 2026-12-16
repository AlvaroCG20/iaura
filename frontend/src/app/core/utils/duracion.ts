/** Texto corto para una duración que informó el juego: «45 s», «12 min 30 s», «1 h 05 min». Sin dato → «—». */
export function formatearDuracion(segundos: number | null | undefined): string {
  if (segundos === null || segundos === undefined || !Number.isFinite(segundos) || segundos <= 0) return '—';
  const total = Math.round(segundos);
  if (total < 60) return `${total} s`;
  const horas = Math.floor(total / 3600);
  const minutos = Math.floor((total % 3600) / 60);
  const resto = total % 60;
  if (horas > 0) return `${horas} h ${String(minutos).padStart(2, '0')} min`;
  return resto ? `${minutos} min ${resto} s` : `${minutos} min`;
}

/** Igual que `formatearDuracion`, pero a partir de minutos (como los entrega el resumen). */
export const formatearMinutos = (minutos: number | null | undefined): string =>
  formatearDuracion(minutos === null || minutos === undefined ? null : minutos * 60);
