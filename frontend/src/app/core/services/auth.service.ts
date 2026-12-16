// core/services/auth.service.ts
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, shareReplay, tap } from 'rxjs';
import { TokenResponse, Usuario } from '../models/usuario.model';
import { environment } from '../../../environments/environment';

const API = environment.apiUrl;
export const TOKEN_KEY = 'iaura_token';
/** Cuándo (según el reloj de ESTE navegador) se recibió el token. La inactividad se mide solo con relojes locales: no depende de que el del computador coincida con el del servidor. */
export const TOKEN_RECIBIDO_KEY = 'iaura_token_recibido';

/** Por qué se cerró la sesión: lo muestra la pantalla de ingreso. */
export type MotivoCierre = 'inactividad' | 'expirada';

export interface PayloadToken {
  sub: string;
  /** Vencimiento y emisión, en segundos (estándar JWT). Los tokens antiguos pueden no traer `iat`. */
  exp?: number;
  iat?: number;
  /** El servidor marca aquí si esta persona puede usar la IA. */
  ia?: boolean;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private usuario$?: Observable<Usuario>;

  constructor(private http: HttpClient, private router: Router) {}

  login(numeroEstudiante: string, password: string): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${API}/auth/login`, { numero_estudiante: numeroEstudiante, password }).pipe(
      tap(res => {
        this.usuario$ = undefined;
        this.guardarToken(res.access_token);
      })
    );
  }

  /**
   * Pide un token nuevo mientras la persona sigue activa. Conserva el perfil ya consultado: es la misma sesión.
   * Lo invoca `SesionService`; no debe llamarse sin actividad, o la sesión nunca se cerraría por inactividad.
   */
  renovar(): Observable<TokenResponse> {
    return this.http.post<TokenResponse>(`${API}/auth/refresh`, {}).pipe(
      tap(res => this.guardarToken(res.access_token))
    );
  }

  /** El usuario actual se consulta una sola vez por sesión; guards, menú y pantallas comparten el resultado. */
  me(): Observable<Usuario> {
    this.usuario$ ??= this.http.get<Usuario>(`${API}/auth/me`).pipe(shareReplay(1));
    return this.usuario$;
  }

  logout(motivo?: MotivoCierre): void {
    this.usuario$ = undefined;
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(TOKEN_RECIBIDO_KEY);
    void this.router.navigate(['/login'], motivo ? { queryParams: { motivo } } : {});
  }

  /** La sesión se cerró en otra pestaña del navegador: aquí solo hay que volver al ingreso. */
  sesionCerradaEnOtraPestana(): void {
    this.usuario$ = undefined;
    if (!this.router.url.startsWith('/login')) void this.router.navigate(['/login']);
  }

  /** El servidor rechazó el token (venció o ya no es válido): se cierra la sesión y se explica en el ingreso. */
  sesionExpirada(tokenRechazado?: string): void {
    const actual = this.getToken();
    // Una respuesta tardía de una petición hecha con un token anterior no debe cerrar la sesión nueva (p. ej., tras volver a ingresar).
    if (!actual || (tokenRechazado !== undefined && tokenRechazado !== actual)) return;
    this.logout('expirada');
  }

  getToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  }

  /** Hay sesión si existe un token. Si ya no vale lo decide el servidor (401), no el reloj de este computador. */
  isLoggedIn(): boolean {
    return !!this.getToken();
  }

  /**
   * Hora local en que se recibió el token actual. Si falta (token anterior a este control), se anota ahora:
   * es lo más optimista, y si el token ya no valía el servidor lo rechazará y se cerrará la sesión.
   */
  tokenRecibidoEn(): number {
    const guardado = Number(localStorage.getItem(TOKEN_RECIBIDO_KEY));
    if (guardado) return guardado;
    const ahora = Date.now();
    if (this.getToken()) localStorage.setItem(TOKEN_RECIBIDO_KEY, String(ahora));
    return ahora;
  }

  private guardarToken(token: string): void {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(TOKEN_RECIBIDO_KEY, String(Date.now()));
  }

  /** Decodifica el payload del JWT sin verificar firma (solo para lectura en cliente). */
  getPayload(): PayloadToken | null {
    const token = this.getToken();
    if (!token) return null;
    try {
      const base64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
      return JSON.parse(atob(base64));
    } catch {
      return null;
    }
  }
}
