// core/services/reportes.service.ts
import { Injectable } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, map } from 'rxjs';
import { HistorialReporte, ReporteDescargado, SolicitudReporte } from '../models/reportes.model';

import { environment } from '../../../environments/environment';

const API = environment.apiUrl;

@Injectable({ providedIn: 'root' })
export class ReportesService {
  constructor(private http: HttpClient) {}

  /** Pide el reporte y devuelve el archivo con el nombre que sugiere el servidor. */
  generar(solicitud: SolicitudReporte): Observable<ReporteDescargado> {
    return this.http.post(`${API}/docente/reportes`, solicitud, { observe: 'response', responseType: 'blob' }).pipe(
      map(r => ({ blob: r.body as Blob, nombre: nombreDeArchivo(r.headers.get('Content-Disposition'), solicitud.formato) })),
    );
  }

  historial(): Observable<HistorialReporte[]> {
    return this.http.get<HistorialReporte[]>(`${API}/docente/reportes/historial`);
  }

  /** Dispara la descarga en el navegador. */
  guardar(archivo: ReporteDescargado): void {
    const url = URL.createObjectURL(archivo.blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = archivo.nombre;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
  }

  /** Con `responseType: 'blob'` el mensaje de error llega dentro de un Blob: se lee para mostrarlo. */
  async mensajeDeError(e: HttpErrorResponse): Promise<string> {
    const generico = 'No pudimos generar el reporte. Inténtalo de nuevo.';
    try {
      const texto = e.error instanceof Blob ? await e.error.text() : '';
      const detalle = (JSON.parse(texto) as { detail?: unknown }).detail;
      if (typeof detalle === 'string') return e.status === 409 ? 'Esa actividad sigue abierta: podrás descargar el reporte cuando se cierre.' : detalle;
    } catch { /* sin detalle legible */ }
    return e.status === 403 ? 'No tienes permisos para generar este reporte.' : generico;
  }
}

/** Lee `filename*=UTF-8''…` (con tildes) o, si falta, `filename="…"`. */
export function nombreDeArchivo(cabecera: string | null, formato: string): string {
  const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(cabecera ?? '');
  if (utf8) { try { return decodeURIComponent(utf8[1]); } catch { /* usa el siguiente */ } }
  const simple = /filename="?([^";]+)"?/i.exec(cabecera ?? '');
  return simple ? simple[1] : `reporte.${formato}`;
}
