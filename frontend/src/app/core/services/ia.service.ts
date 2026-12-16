// core/services/ia.service.ts
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import {
  ContextualizacionesSesionResponse,
  ContextualizacionItem,
  EstadoRecomendaciones,
  EstadoTrabajoContextualizacion,
  PerfilAlumnoIntereses,
  PreguntasEstudiante,
} from '../models/ia.model';

import { environment } from '../../../environments/environment';

const API = environment.apiUrl;

@Injectable({
  providedIn: 'root',
})
export class IaService {
  constructor(private http: HttpClient) {}

  getMisIntereses(): Observable<PerfilAlumnoIntereses> {
    return this.http.get<PerfilAlumnoIntereses>(`${API}/alumno/intereses`);
  }

  getContextualizacionesSesion(idSesion: number): Observable<ContextualizacionesSesionResponse> {
    return this.http.get<ContextualizacionesSesionResponse>(
      `${API}/docente/sesiones/${idSesion}/contextualizaciones`
    );
  }

  /** Las preguntas de la actividad como las recibe este estudiante (contextualizadas o base). */
  getPreguntasEstudiante(idSesion: number, idUsuario: number): Observable<PreguntasEstudiante> {
    return this.http.get<PreguntasEstudiante>(`${API}/docente/sesiones/${idSesion}/alumnos/${idUsuario}/preguntas`);
  }

  iniciarContextualizacion(idSesion: number, forzar = false): Observable<EstadoTrabajoContextualizacion> {
    return this.http.post<EstadoTrabajoContextualizacion>(`${API}/docente/sesiones/${idSesion}/contextualizar`, {
      forzar,
    });
  }

  consultarProgreso(idSesion: number): Observable<EstadoTrabajoContextualizacion | null> {
    return this.http.get<EstadoTrabajoContextualizacion | null>(
      `${API}/docente/sesiones/${idSesion}/contextualizar/progreso`
    );
  }

  generarRecomendaciones(idSesion: number): Observable<EstadoRecomendaciones> {
    return this.http.post<EstadoRecomendaciones>(`${API}/docente/sesiones/${idSesion}/recomendaciones-ia/generar`, {});
  }

  estadoRecomendaciones(idSesion: number): Observable<EstadoRecomendaciones | null> {
    return this.http.get<EstadoRecomendaciones | null>(`${API}/docente/sesiones/${idSesion}/recomendaciones-ia/estado`);
  }

  cancelarTrabajo(idTrabajo: number): Observable<any> {
    return this.http.post(`${API}/docente/trabajos-contextualizacion/${idTrabajo}/cancelar`, {});
  }

  /** Borra todas las plantillas de la actividad y las asignaciones de la sesión (vuelve al estado inicial). */
  eliminarPlantillas(idSesion: number): Observable<{ message: string; plantillas: number; asignaciones: number }> {
    return this.http.delete<{ message: string; plantillas: number; asignaciones: number }>(
      `${API}/docente/sesiones/${idSesion}/plantillas`
    );
  }

  exportarPlantillasJson(idSesion: number): Observable<any> {
    return this.http.get(`${API}/docente/sesiones/${idSesion}/plantillas/exportar`);
  }

  importarPlantillasJson(idSesion: number, plantillas: any[]): Observable<any> {
    return this.http.post(`${API}/docente/sesiones/${idSesion}/plantillas/importar`, {
      plantillas,
    });
  }

  aprobarCategoriaLote(idSesion: number, idCategoria: number): Observable<any> {
    return this.http.post(`${API}/docente/sesiones/${idSesion}/aprobar-categoria`, {
      id_categoria: idCategoria,
    });
  }

  aprobarPlantillasLote(idSesion: number, idsContextualizacion: number[]): Observable<{ message: string; aprobadas: number }> {
    return this.http.post<{ message: string; aprobadas: number }>(
      `${API}/docente/sesiones/${idSesion}/aprobar-plantillas`,
      { ids_contextualizacion: idsContextualizacion }
    );
  }

  actualizarPlantilla(
    idSesion: number,
    idContextualizacion: number,
    cambios: { estado?: string; pregunta_ctx?: string; motivo_rechazo?: string }
  ): Observable<ContextualizacionItem> {
    return this.http.patch<ContextualizacionItem>(
      `${API}/docente/sesiones/${idSesion}/contextualizaciones/${idContextualizacion}`,
      cambios
    );
  }
}
