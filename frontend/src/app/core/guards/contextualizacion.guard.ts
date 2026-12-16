import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';
import { PermisosService } from '../services/permisos.service';

export const contextualizacionGuard: CanActivateFn = () => {
  const permisos = inject(PermisosService);
  const router = inject(Router);

  return permisos.puedeContextualizar().pipe(
    map(permitido => permitido ? true : router.createUrlTree(['/docente/dashboard'])),
  );
};
