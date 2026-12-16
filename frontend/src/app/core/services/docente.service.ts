// core/services/docente.service.ts
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { AlumnoEnCurso, CursoDocente } from '../models/usuario.model';
import { ResultadoPapel } from '../models/admin.model';
import { PruebaPapelDetalle, PruebaPapelResumen } from '../models/prueba-papel.model';

import { environment } from '../../../environments/environment';

const API = environment.apiUrl;

@Injectable({ providedIn: 'root' })
export class DocenteService {
  constructor(private http: HttpClient) {}

  getCursos(): Observable<CursoDocente[]> {
    return this.http.get<CursoDocente[]>(`${API}/docente/cursos`);
  }

  getAlumnosCurso(idCursoAnio: number): Observable<AlumnoEnCurso[]> {
    return this.http.get<AlumnoEnCurso[]>(`${API}/docente/cursos/${idCursoAnio}/alumnos`);
  }

  /** Pruebas en papel de mis cursos. */
  getPruebasPapel(): Observable<PruebaPapelResumen[]> {
    return this.http.get<PruebaPapelResumen[]>(`${API}/docente/papel/salas`);
  }

  getPruebaPapel(idSesion: number): Observable<PruebaPapelDetalle> {
    return this.http.get<PruebaPapelDetalle>(`${API}/docente/papel/salas/${idSesion}`);
  }

  /** CSV con los estudiantes del curso y una columna por pregunta. */
  plantillaPapel(idSesion: number): Observable<Blob> {
    return this.http.get(`${API}/docente/papel/salas/${idSesion}/plantilla`, { responseType: 'blob' });
  }

  /** `aplicar=false` solo revisa (no guarda nada); `true` sube las respuestas y deja los resultados calculados. */
  importarPapel(idSesion: number, texto: string, aplicar: boolean): Observable<ResultadoPapel> {
    return this.http.post<ResultadoPapel>(`${API}/docente/papel/salas/${idSesion}/importar`, { texto, aplicar });
  }
}
