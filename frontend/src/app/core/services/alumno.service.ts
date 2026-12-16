// core/services/alumno.service.ts
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { ActividadRealizada } from '../models/usuario.model';

import { environment } from '../../../environments/environment';

const API = environment.apiUrl;

@Injectable({ providedIn: 'root' })
export class AlumnoService {
  constructor(private http: HttpClient) {}

  getActividades(): Observable<ActividadRealizada[]> {
    return this.http.get<ActividadRealizada[]>(`${API}/alumno/actividades`);
  }

  /** «¿Te ayudó?»: sí o no sobre una de sus recomendaciones. */
  valorarRecomendacion(idRecomendacion: number, indice: number, util: boolean): Observable<void> {
    return this.http.post<void>(`${API}/alumno/recomendaciones/${idRecomendacion}/valoracion`, { indice, util });
  }
}
