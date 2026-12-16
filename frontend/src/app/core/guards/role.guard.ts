// core/guards/role.guard.ts
import { inject } from '@angular/core';
import { CanActivateFn, Router, ActivatedRouteSnapshot } from '@angular/router';
import { map, catchError, of } from 'rxjs';
import { AuthService } from '../services/auth.service';

export const roleGuard: CanActivateFn = (route: ActivatedRouteSnapshot) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  const requiredRole: string = route.data['role'];

  return auth.me().pipe(
    map(user => {
      if (user.rol?.nombre === requiredRole) return true;
      // Redirigir al dashboard correcto según el rol real
      const dest = user.rol?.nombre === 'Docente' ? '/docente/dashboard' : '/alumno/dashboard';
      router.navigate([dest]);
      return false;
    }),
    catchError(() => {
      // Si el servidor rechazó el token, el interceptor ya cerró la sesión y llevó al ingreso con su motivo: no se repite.
      if (auth.getToken()) router.navigate(['/login']);
      return of(false);
    })
  );
};
