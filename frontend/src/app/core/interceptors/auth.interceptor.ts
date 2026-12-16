// core/interceptors/auth.interceptor.ts
import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { AuthService } from '../services/auth.service';

/** En estas rutas un 401 no significa «sesión vencida»: en el ingreso son credenciales incorrectas y la renovación la maneja `SesionService`. */
const esRutaDeAutenticacion = (url: string) => /\/auth\/(login|refresh)(\?|$)/.test(url);

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(AuthService);
  const token = auth.getToken();

  if (!token) return next(req);

  return next(req.clone({ setHeaders: { Authorization: `Bearer ${token}` } })).pipe(
    // Si el servidor rechaza el token (venció o ya no es válido) se cierra la sesión y se explica en el ingreso,
    // en lugar de dejar pantallas con errores sueltos.
    catchError(err => {
      if (err instanceof HttpErrorResponse && err.status === 401 && !esRutaDeAutenticacion(req.url)) auth.sesionExpirada(token);
      return throwError(() => err);
    }),
  );
};
