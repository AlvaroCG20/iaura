/** Largo máximo del número de estudiante; el backend (`validate_numero_estudiante`) usa el mismo. */
export const LARGO_MAXIMO_NUMERO = 12;

/** Deja solo dígitos (al pegar «12.345-6» queda «123456») y corta al largo máximo. */
export function limpiarNumeroEstudiante(valor: string): string {
  return valor.replace(/\D/g, '').slice(0, LARGO_MAXIMO_NUMERO);
}

/** El número de estudiante son solo dígitos, de 1 a 12. Misma regla que el backend. */
export function numeroEstudianteValido(valor: string): boolean {
  return new RegExp(`^\\d{1,${LARGO_MAXIMO_NUMERO}}$`).test(valor.trim());
}
