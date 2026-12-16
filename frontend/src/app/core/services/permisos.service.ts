import { Injectable, inject } from '@angular/core';
import { catchError, map, Observable, of } from 'rxjs';
import { AuthService } from './auth.service';

/** Fuente única de las reglas de acceso especiales; guards, menú y pantallas la consultan aquí. */
@Injectable({ providedIn: 'root' })
export class PermisosService {
  private readonly auth = inject(AuthService);

  puedeContextualizar(): Observable<boolean> {
    return this.auth.me().pipe(
      map(user => user.puede_usar_ia === true),
      catchError(() => of(false)),
    );
  }

  /** ¿Puede entrar al panel de administración? Lo decide el servidor (`es_admin` en `/auth/me`). */
  esAdministrador(): Observable<boolean> {
    return this.auth.me().pipe(
      map(user => user.es_admin === true),
      catchError(() => of(false)),
    );
  }

  /** Lectura inmediata desde el token (lo emite el servidor), para pantallas que deciden al iniciar. */
  puedeContextualizarSync(): boolean {
    return this.auth.getPayload()?.ia === true;
  }
}
