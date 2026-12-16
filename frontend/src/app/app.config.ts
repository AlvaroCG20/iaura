import { ApplicationConfig, inject, provideAppInitializer, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter } from '@angular/router';
import { provideHttpClient, withInterceptors } from '@angular/common/http';

import { routes } from './app.routes';
import { authInterceptor } from './core/interceptors/auth.interceptor';
import { NavegacionService } from './core/services/navegacion.service';
import { ICONOS } from './shared/ui/icon/iconos';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes),
    provideHttpClient(withInterceptors([authInterceptor])),
    ICONOS,
    // Debe existir desde el arranque para ver la primera navegación y saber si hay historial al que volver.
    provideAppInitializer(() => { inject(NavegacionService); }),
  ],
};
