/** Prueba en papel vista por la docente: la sala la crea quien administra, ella solo sube las respuestas. */
export interface PruebaPapelResumen {
  id_sesion: number;
  codigo: string;
  actividad: string;
  curso: string;
  fecha: string | null;
  matriculados: number;
  con_respuestas: number;
  resultados_listos: boolean;
}

export interface EstudiantePapel {
  numero_estudiante: string;
  nombre: string;
  subio: boolean;
  correctas: number | null;
  total: number;
}

export interface PruebaPapelDetalle {
  id_sesion: number;
  codigo: string;
  actividad: string;
  curso: string;
  n_preguntas: number;
  matriculados: number;
  con_respuestas: number;
  resultados_listos: boolean;
  estudiantes: EstudiantePapel[];
}
