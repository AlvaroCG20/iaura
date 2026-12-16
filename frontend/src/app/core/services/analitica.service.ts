// core/services/analitica.service.ts
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ExplicacionPregunta, ExploracionCurricular, NotasError, PreguntaExplorable, ResumenInteraccionEstudiante } from '../models/exploracion.model';
import {
  ActividadEstudiante,
  AnaliticaCurso,
  AnaliticaEstudiante,
  AlumnoDashboardResumen,
  DocenteDashboardResumen,
  EvidenciaInteraccionPregunta,
  SesionResumenDocente,
  AlumnoSesionItem,
  PreguntaActividad,
} from '../models/analitica.model';

import { environment } from '../../../environments/environment';

const API = environment.apiUrl;

@Injectable({ providedIn: 'root' })
export class AnaliticaService {
  constructor(private http: HttpClient) {}

  getExploracion(id: number, incluir: boolean, umbral = 50): Observable<ExploracionCurricular> {
    return this.http.get<ExploracionCurricular>(`${API}/docente/sesiones/${id}/analitica/exploracion`,
      { params: { incluir_no_finalizados: incluir, umbral } });
  }

  getExplicacionPregunta(idSesion: number, idPregunta: number): Observable<ExplicacionPregunta> {
    return this.http.get<ExplicacionPregunta>(`${API}/docente/sesiones/${idSesion}/preguntas/${idPregunta}/explicacion`);
  }

  guardarExplicacionPregunta(idSesion: number, idPregunta: number, pasos: string[]): Observable<ExplicacionPregunta> {
    return this.http.put<ExplicacionPregunta>(`${API}/docente/sesiones/${idSesion}/preguntas/${idPregunta}/explicacion`, { pasos });
  }

  getNotasError(idSesion: number, idPregunta: number): Observable<NotasError> {
    return this.http.get<NotasError>(`${API}/docente/sesiones/${idSesion}/preguntas/${idPregunta}/notas-error`);
  }

  guardarNotasError(idSesion: number, idPregunta: number, notas: Record<number, string>): Observable<NotasError> {
    return this.http.put<NotasError>(`${API}/docente/sesiones/${idSesion}/preguntas/${idPregunta}/notas-error`, { notas });
  }

  /** Borrador de la IA para las notas por distractor. No se guarda: solo llena el editor. */
  sugerirNotasError(idSesion: number, idPregunta: number): Observable<{ sugerencias: Record<number, string> }> {
    return this.http.post<{ sugerencias: Record<number, string> }>(
      `${API}/docente/sesiones/${idSesion}/preguntas/${idPregunta}/notas-error/sugerir`, {});
  }

  getDetallePregunta(id: number, pregunta: number, incluir: boolean): Observable<PreguntaExplorable> {
    return this.http.get<PreguntaExplorable>(`${API}/docente/sesiones/${id}/analitica/preguntas/${pregunta}`,
      { params: { incluir_no_finalizados: incluir } });
  }

  // ==========================================
  // Alumno
  // ==========================================
  getResumenAlumno(): Observable<AlumnoDashboardResumen> {
    return this.http.get<AlumnoDashboardResumen>(`${API}/alumno/resumen`);
  }

  getAnaliticaParticipacion(idParticipacion: number): Observable<AnaliticaEstudiante> {
    return this.http.get<AnaliticaEstudiante>(
      `${API}/alumno/participaciones/${idParticipacion}/analitica`
    );
  }

  // ==========================================
  // Docente
  // ==========================================
  /** Resumen del inicio del docente: de un curso (`idCursoAnio`) o, sin él, de todos sus cursos del año. */
  getResumenDocente(idCursoAnio?: number | null): Observable<DocenteDashboardResumen> {
    return this.http.get<DocenteDashboardResumen>(`${API}/docente/resumen`,
      { params: idCursoAnio ? { id_curso_anio: idCursoAnio } : {} });
  }

  getSesionesCurso(idCursoAnio: number): Observable<SesionResumenDocente[]> {
    return this.http.get<SesionResumenDocente[]>(
      `${API}/docente/cursos/${idCursoAnio}/sesiones`
    );
  }

  getAnaliticaCurso(
    idSesion: number,
    incluirNoFinalizados: boolean = true
  ): Observable<AnaliticaCurso> {
    return this.http.get<AnaliticaCurso>(
      `${API}/docente/sesiones/${idSesion}/analitica?incluir_no_finalizados=${incluirNoFinalizados}`
    );
  }

  getPreguntasActividad(idSesion: number): Observable<PreguntaActividad[]> {
    return this.http.get<PreguntaActividad[]>(`${API}/docente/sesiones/${idSesion}/preguntas`);
  }

  getAlumnosSesion(idSesion: number): Observable<AlumnoSesionItem[]> {
    return this.http.get<AlumnoSesionItem[]>(
      `${API}/docente/sesiones/${idSesion}/alumnos`
    );
  }

  getAnaliticaAlumnoParaDocente(
    idSesion: number,
    idUsuario: number
  ): Observable<AnaliticaEstudiante> {
    return this.http.get<AnaliticaEstudiante>(
      `${API}/docente/sesiones/${idSesion}/alumnos/${idUsuario}/analitica`
    );
  }

  getEvidenciaInteraccionPregunta(
    idSesion: number,
    idUsuario: number,
    idPregunta: number
  ): Observable<EvidenciaInteraccionPregunta> {
    return this.http.get<EvidenciaInteraccionPregunta>(
      `${API}/docente/sesiones/${idSesion}/alumnos/${idUsuario}/preguntas/${idPregunta}/interacciones`
    );
  }

  getResumenInteracciones(idSesion: number, idUsuario: number): Observable<ResumenInteraccionEstudiante> {
    return this.http.get<ResumenInteraccionEstudiante>(
      `${API}/docente/sesiones/${idSesion}/alumnos/${idUsuario}/interacciones`
    );
  }

  getActividadesEstudiante(idUsuario: number): Observable<ActividadEstudiante[]> {
    return this.http.get<ActividadEstudiante[]>(`${API}/docente/estudiantes/${idUsuario}/actividades`);
  }

  cerrarSesion(idSesion: number): Observable<any> {
    return this.http.post(`${API}/docente/sesiones/${idSesion}/cerrar`, {});
  }

  recalcularSesion(idSesion: number): Observable<any> {
    return this.http.post(`${API}/docente/sesiones/${idSesion}/analitica/recalcular`, {});
  }
}
