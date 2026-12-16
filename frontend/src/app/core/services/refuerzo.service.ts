import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  ConfigRefuerzo, HistorialRefuerzo, OpcionesRefuerzo, Refuerzo, RefuerzoDocenteResumen,
} from '../models/refuerzo.model';

const API = environment.apiUrl;

@Injectable({ providedIn: 'root' })
export class RefuerzoService {
  private readonly http = inject(HttpClient);

  opciones(idParticipacion: number): Observable<OpcionesRefuerzo> {
    return this.http.get<OpcionesRefuerzo>(`${API}/alumno/refuerzos/opciones`, { params: { id_participacion: idParticipacion } });
  }

  historial(): Observable<HistorialRefuerzo> {
    return this.http.get<HistorialRefuerzo>(`${API}/alumno/refuerzos`);
  }

  /** Aquí se invoca a la IA, y solo porque el estudiante lo pidió. */
  crear(idParticipacion: number, config: ConfigRefuerzo): Observable<Refuerzo> {
    return this.http.post<Refuerzo>(`${API}/alumno/refuerzos`, { id_participacion: idParticipacion, config });
  }

  obtener(id: number): Observable<Refuerzo> {
    return this.http.get<Refuerzo>(`${API}/alumno/refuerzos/${id}`);
  }

  iniciar(id: number): Observable<Refuerzo> {
    return this.http.post<Refuerzo>(`${API}/alumno/refuerzos/${id}/iniciar`, {});
  }

  responder(id: number, numero: number, alternativa: number | null): Observable<Refuerzo> {
    return this.http.put<Refuerzo>(`${API}/alumno/refuerzos/${id}/ejercicios/${numero}/respuesta`, { alternativa });
  }

  finalizar(id: number): Observable<Refuerzo> {
    return this.http.post<Refuerzo>(`${API}/alumno/refuerzos/${id}/finalizar`, {});
  }

  resumenDocente(idSesion: number): Observable<RefuerzoDocenteResumen> {
    return this.http.get<RefuerzoDocenteResumen>(`${API}/docente/sesiones/${idSesion}/refuerzo/resumen`);
  }
}
