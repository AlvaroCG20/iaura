import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { Calificaciones, EscalaNotas } from '../models/calificaciones.model';

const API = `${environment.apiUrl}/docente/sesiones`;

@Injectable({ providedIn: 'root' })
export class CalificacionesService {
  private readonly http = inject(HttpClient);

  obtener(idSesion: number): Observable<Calificaciones> {
    return this.http.get<Calificaciones>(`${API}/${idSesion}/calificaciones`);
  }
  guardarEscala(idSesion: number, escala: EscalaNotas): Observable<Calificaciones> {
    return this.http.put<Calificaciones>(`${API}/${idSesion}/calificaciones/escala`, escala);
  }
  ajustar(idSesion: number, idUsuario: number, nota: number, motivo: string): Observable<Calificaciones> {
    return this.http.put<Calificaciones>(`${API}/${idSesion}/calificaciones/ajustes/${idUsuario}`, { nota, motivo });
  }
  quitarAjuste(idSesion: number, idUsuario: number): Observable<Calificaciones> {
    return this.http.delete<Calificaciones>(`${API}/${idSesion}/calificaciones/ajustes/${idUsuario}`);
  }
}
