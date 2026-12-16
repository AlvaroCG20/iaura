/** Reportes descargables del docente (PDF y Excel). */

export type TipoReporte = 'informe_actividad' | 'informe_estudiante' | 'planilla_curso' | 'notas_actividad';
export type FormatoReporte = 'pdf' | 'xlsx';

export interface SolicitudReporte {
  tipo: TipoReporte;
  formato: FormatoReporte;
  id_sesion?: number;
  id_usuario?: number;
  id_curso_anio?: number;
  incluir_numero: boolean;
  incluir_recomendaciones_ia: boolean;
  solo_recorrido_completo: boolean;
}

export interface ReporteDescargado {
  blob: Blob;
  nombre: string;
}

export interface HistorialReporte {
  id: number;
  tipo: TipoReporte;
  formato: FormatoReporte;
  titulo: string;
  alcance: { id_sesion?: number; id_usuario?: number; id_curso_anio?: number; incluir_recomendaciones_ia?: boolean; solo_recorrido_completo?: boolean };
  incluye_numero: boolean;
  creado_en: string;
}

export const ETIQUETA_TIPO_REPORTE: Record<TipoReporte, string> = {
  informe_actividad: 'Informe de actividad',
  informe_estudiante: 'Informe individual',
  planilla_curso: 'Planilla del curso',
  notas_actividad: 'Calificaciones de la actividad',
};
