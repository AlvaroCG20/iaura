// core/services/sesion.service.ts
import { DestroyRef, Injectable, NgZone, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService, MotivoCierre, TOKEN_KEY } from './auth.service';

/** Marca compartida entre pestañas: la inactividad se mide para toda la sesión, no para cada pestaña. */
const CLAVE_ACTIVIDAD = 'iaura_ultima_actividad';
const REVISAR_CADA_MS = 1000;
const ESCRIBIR_ACTIVIDAD_CADA_MS = 10_000;
const REINTENTO_RENOVAR_MS = 15_000;
/** Tope de seguridad: nunca más de una renovación por minuto, pase lo que pase. */
const RENOVAR_ESPACIADO_MS = 60_000;
/** Cuánto antes del cierre por inactividad se avisa. */
export const AVISO_ANTES_MS = 2 * 60 * 1000;
/** Duración del token si el antiguo no trae `iat` (60 min era el valor fijo antes de la renovación). */
const VIDA_POR_DEFECTO_MS = 60 * 60 * 1000;
const EVENTOS_DE_ACTIVIDAD = ['pointerdown', 'pointermove', 'keydown', 'wheel', 'touchstart', 'scroll'] as const;

export interface EstadoSesion {
  /** Todos los tiempos en milisegundos. */
  ahora: number;
  /** Cuándo vence el token y cuándo se emitió. */
  vence: number;
  emitido: number;
  /** Última vez que la persona hizo algo en la plataforma. */
  ultimaActividad: number;
  /** Tareas en curso (reforzamiento, generaciones…) que cuentan como actividad aunque no haya clics. */
  bloqueos: number;
}

export interface DecisionSesion {
  cerrar: false | MotivoCierre;
  renovar: boolean;
  /** Segundos que faltan para cerrar por inactividad si ya corresponde avisar; null si no. */
  avisarEnSegundos: number | null;
}

/**
 * La regla de la sesión, sin efectos: el token vive `vida` (= minutos de inactividad permitidos).
 * - Se cierra por inactividad al cumplirse `vida` desde la última actividad, salvo que haya una tarea en curso.
 * - Se renueva al pasar la mitad de su vida si hubo actividad desde que se emitió (o hay una tarea en curso).
 * - Se avisa 2 minutos antes de cerrar por inactividad.
 */
export function decidirSesion(e: EstadoSesion): DecisionSesion {
  const vida = e.vence - e.emitido;
  const inactivo = e.ahora - e.ultimaActividad;
  // Primero la inactividad: si ambas cosas coinciden, es lo que le explica algo a la persona («expirada» solo si no hubo causa clara).
  if (e.bloqueos === 0 && inactivo >= vida) return { cerrar: 'inactividad', renovar: false, avisarEnSegundos: null };
  if (e.vence <= e.ahora) return { cerrar: 'expirada', renovar: false, avisarEnSegundos: null };

  const activo = e.bloqueos > 0 || e.ultimaActividad > e.emitido;
  const renovar = activo && e.vence - e.ahora <= vida / 2;
  const faltan = vida - inactivo;
  const avisar = e.bloqueos === 0 && faltan <= AVISO_ANTES_MS;
  return { cerrar: false, renovar, avisarEnSegundos: avisar ? Math.ceil(faltan / 1000) : null };
}

/**
 * Mantiene la sesión: la renueva mientras la persona está activa y la cierra tras un rato de inactividad,
 * avisando antes. Las tareas largas (reforzamiento, generaciones con IA) piden `mantenerActiva()` para no cortarse.
 */
@Injectable({ providedIn: 'root' })
export class SesionService {
  private readonly auth = inject(AuthService);
  private readonly zone = inject(NgZone);

  /** Segundos para el cierre por inactividad mientras el aviso está visible; null si no hay aviso. */
  readonly avisoSegundos = signal<number | null>(null);

  private bloqueos = 0;
  private ultimaActividadLocal = Date.now();
  private ultimaEscritura = 0;
  private renovando = false;
  private proximoIntento = 0;

  constructor() {
    this.zone.runOutsideAngular(() => {
      const alActividad = () => this.registrarActividad();
      for (const evento of EVENTOS_DE_ACTIVIDAD) window.addEventListener(evento, alActividad, { passive: true, capture: true });
      const alCambiarAlmacenamiento = (e: StorageEvent) => {
        if (e.key === TOKEN_KEY && !e.newValue) this.zone.run(() => this.auth.sesionCerradaEnOtraPestana());
      };
      window.addEventListener('storage', alCambiarAlmacenamiento);
      const alVolver = () => { if (document.visibilityState === 'visible') this.revisar(); };
      document.addEventListener('visibilitychange', alVolver);
      const reloj = setInterval(() => this.revisar(), REVISAR_CADA_MS);

      inject(DestroyRef).onDestroy(() => {
        for (const evento of EVENTOS_DE_ACTIVIDAD) window.removeEventListener(evento, alActividad, { capture: true });
        window.removeEventListener('storage', alCambiarAlmacenamiento);
        document.removeEventListener('visibilitychange', alVolver);
        clearInterval(reloj);
      });
    });
  }

  /**
   * Declara una tarea en curso (por ejemplo, un reforzamiento que se está resolviendo): mientras exista, la sesión se
   * renueva y no se cierra por inactividad. Devuelve la función que la libera; hay que llamarla al terminar.
   */
  mantenerActiva(): () => void {
    this.bloqueos += 1;
    let liberada = false;
    return () => {
      if (liberada) return;
      liberada = true;
      this.bloqueos -= 1;
      this.registrarActividad();   // terminar una tarea cuenta como actividad: no se cierra al instante
    };
  }

  /** La persona hizo algo (o pidió seguir conectada): reinicia el conteo de inactividad. */
  registrarActividad(): void {
    const ahora = Date.now();
    this.ultimaActividadLocal = ahora;
    if (ahora - this.ultimaEscritura >= ESCRIBIR_ACTIVIDAD_CADA_MS) {
      this.ultimaEscritura = ahora;
      try { localStorage.setItem(CLAVE_ACTIVIDAD, String(ahora)); } catch { /* sin almacenamiento: se mide solo en esta pestaña */ }
    }
  }

  private ultimaActividad(): number {
    let compartida = 0;
    try { compartida = Number(localStorage.getItem(CLAVE_ACTIVIDAD)) || 0; } catch { /* idem */ }
    return Math.max(this.ultimaActividadLocal, compartida);
  }

  /** Un ciclo de revisión; público para poder probarlo con relojes simulados. */
  revisar(): void {
    const payload = this.auth.getPayload();
    if (!this.auth.getToken() || !payload?.exp) {
      this.ocultarAviso();
      return;
    }
    // Solo se usa la DURACIÓN del token (exp − iat); el inicio es la hora local en que se recibió. Así un reloj
    // adelantado o atrasado respecto del servidor no provoca renovaciones sin fin ni cierres antes de tiempo.
    const vida = payload.iat ? (payload.exp - payload.iat) * 1000 : VIDA_POR_DEFECTO_MS;
    const emitido = this.auth.tokenRecibidoEn();
    const vence = emitido + vida;
    const d = decidirSesion({ ahora: Date.now(), vence, emitido, ultimaActividad: this.ultimaActividad(), bloqueos: this.bloqueos });

    if (d.cerrar) {
      this.zone.run(() => { this.ocultarAviso(); this.auth.logout(d.cerrar as MotivoCierre); });
      return;
    }
    if (d.renovar) this.renovar();
    if (d.avisarEnSegundos !== this.avisoSegundos()) this.zone.run(() => this.avisoSegundos.set(d.avisarEnSegundos));
  }

  private renovar(): void {
    if (this.renovando || Date.now() < this.proximoIntento) return;
    this.renovando = true;
    this.auth.renovar().subscribe({
      next: () => { this.renovando = false; this.proximoIntento = Date.now() + RENOVAR_ESPACIADO_MS; },
      error: (e: HttpErrorResponse) => {
        this.renovando = false;
        // 401: el servidor ya no acepta la sesión (venció o llegó a su duración máxima). Otro error (red): se reintenta.
        if (e.status === 401) this.zone.run(() => { this.ocultarAviso(); this.auth.logout('expirada'); });
        else this.proximoIntento = Date.now() + REINTENTO_RENOVAR_MS;
      },
    });
  }

  private ocultarAviso(): void {
    if (this.avisoSegundos() !== null) this.zone.run(() => this.avisoSegundos.set(null));
  }
}
