import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';
import { PermisosService } from '../services/permisos.service';

/** Solo administradores (lo decide el servidor). Cualquier otra persona vuelve a su inicio docente. */
export const adminGuard: CanActivateFn = () => {
  const permisos = inject(PermisosService);
  const router = inject(Router);

  return permisos.esAdministrador().pipe(
    map(permitido => permitido ? true : router.createUrlTree(['/docente/dashboard'])),
  );
};
