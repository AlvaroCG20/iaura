/**
 * Listas de verificación de cada buena práctica (código del indicador de `indicadores_practica.py`).
 * Son texto fijo, escrito una vez: la IA solo elige a cuál apunta una recomendación, no inventa los pasos.
 */
export interface ListaVerificacion {
  titulo: string;
  pasos: string[];
}

export const LISTAS_VERIFICACION: Record<string, ListaVerificacion> = {
  balance_de_cambios_positivo: {
    titulo: 'Repite lo que te funcionó',
    pasos: [
      'Cuando termines una pregunta, vuelve a leerla una vez más.',
      'Comprueba tu respuesta con un número o reemplazando en el enunciado.',
      'Cambia solo si puedes decir en voz baja por qué la nueva es mejor.',
    ],
  },
  balance_de_cambios: {
    titulo: 'Antes de cambiar una respuesta',
    pasos: [
      'Vuelve a leer la pregunta completa, sin mirar lo que elegiste.',
      'Pregúntate: ¿qué dato nuevo encontré que me haga cambiar?',
      'Comprueba tu primera respuesta reemplazando en el enunciado. Si funciona, déjala.',
    ],
  },
  recorrido_completo: {
    titulo: 'Para repetir tu recorrido',
    pasos: [
      'Antes de entregar, recuerda cuántas preguntas encontraste.',
      'Si te sobra tiempo, vuelve a las que tuviste más dudas.',
    ],
  },
  preguntas_sin_ver: {
    titulo: 'Para no dejar preguntas sin ver',
    pasos: [
      'Antes de entregar, revisa que hayas visitado todos los lugares del juego.',
      'Lleva la cuenta de cuántas preguntas encontraste.',
      'Reserva los últimos minutos para buscar las que faltan.',
    ],
  },
  revision_sin_deteccion: {
    titulo: 'Para revisar de otra forma',
    pasos: [
      'Reemplaza tu respuesta en el enunciado y comprueba si se cumple.',
      'Resuelve la pregunta por otro camino, por ejemplo con un número pequeño.',
      'Si las dos formas coinciden, deja la respuesta; si no, busca dónde difieren.',
    ],
  },
  apuro_relativo: {
    titulo: 'Para no responder con apuro',
    pasos: [
      'Lee el enunciado completo y subraya qué te preguntan.',
      'Resuelve en el papel antes de mirar las alternativas.',
      'Descarta las alternativas que no pueden ser y recién ahí elige.',
    ],
  },
  atasco: {
    titulo: 'Si una pregunta se te hace larga',
    pasos: [
      'Márcala y anota qué datos tienes y dónde te trabaste.',
      'Sigue con las demás preguntas.',
      'Vuelve al final con la cabeza fresca y retoma desde tus notas.',
    ],
  },
  dejo_y_volvio: {
    titulo: 'Para dejar una pregunta para después',
    pasos: [
      'Antes de dejarla, anota en el papel qué datos tienes.',
      'Responde primero las que sí sabes.',
      'Al volver, retoma desde tus notas en lugar de empezar de cero.',
    ],
  },
  correcta_a_incorrecta: {
    titulo: 'Antes de cambiar una respuesta',
    pasos: [
      'Vuelve a leer la pregunta completa, sin mirar lo que elegiste.',
      'Pregúntate: ¿qué dato nuevo encontré que me haga cambiar?',
      'Comprueba tu primera respuesta reemplazando en el enunciado. Si funciona, déjala.',
    ],
  },
  incorrecta_a_correcta: {
    titulo: 'Revisar te ayudó: repítelo',
    pasos: [
      'Cuando termines una pregunta, vuelve a leerla una vez más.',
      'Comprueba tu respuesta con un número o reemplazando en el enunciado.',
      'Cambia solo si encontraste el motivo del error.',
    ],
  },
  rapida_y_errada: {
    titulo: 'Para no responder con apuro',
    pasos: [
      'Lee el enunciado completo y subraya qué te preguntan.',
      'Resuelve en el papel antes de mirar las alternativas.',
      'Descarta las alternativas que no pueden ser y recién ahí elige.',
    ],
  },
  vista_sin_responder: {
    titulo: 'Si una pregunta se te hace difícil',
    pasos: [
      'Anota qué datos tienes y qué te piden.',
      'Prueba con un caso simple, por ejemplo un número pequeño.',
      'Si no sale, elige tu mejor opción y sigue: puedes volver al final.',
    ],
  },
  no_descubiertas: {
    titulo: 'Para no dejar preguntas sin ver',
    pasos: [
      'Antes de entregar, revisa que hayas visitado todos los lugares del juego.',
      'Lleva la cuenta de cuántas preguntas encontraste.',
      'Reserva los últimos minutos para buscar las que faltan.',
    ],
  },
  reaperturas: {
    titulo: 'Cuando vuelves a una pregunta',
    pasos: [
      'Escribe en el papel dónde te quedaste la primera vez.',
      'Retoma desde ese punto en lugar de empezar de cero.',
      'Si vuelves por tercera vez, pide ayuda o compara con un ejemplo parecido.',
    ],
  },
};
