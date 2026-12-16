import { ChangeDetectionStrategy, Component, ElementRef, inject, signal, viewChild } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { AbstractControl, FormControl, FormGroup, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { AuthService, MotivoCierre } from '../../core/services/auth.service';
import { LARGO_MAXIMO_NUMERO, limpiarNumeroEstudiante, numeroEstudianteValido } from '../../core/utils/numero-estudiante';
import { IconComponent } from '../../shared/ui/icon/icon';

const CLAVE_NUMERO_RECORDADO = 'iaura_numero_recordado';
/** Clave de cuando se usaba el RUT: se borra para no dejar ese dato guardado en el equipo. */
const CLAVE_RUT_ANTIGUA = 'iaura_rut_recordado';

/** Explicación que se muestra al llegar al ingreso después de que la sesión se cerró (`?motivo=`). */
const MOTIVOS: Record<MotivoCierre, { titulo: string; detalle: string }> = {
  inactividad: {
    titulo: 'Cerramos tu sesión por inactividad',
    detalle: 'Para proteger tu cuenta, la sesión se cierra tras un rato sin usar la plataforma. Ingresa de nuevo para continuar.',
  },
  expirada: {
    titulo: 'Tu sesión terminó',
    detalle: 'Venció o alcanzó su duración máxima. Ingresa de nuevo para continuar.',
  },
};

function numeroConFormatoValido(control: AbstractControl): ValidationErrors | null {
  const valor = String(control.value ?? '');
  return !valor || numeroEstudianteValido(valor) ? null : { numeroInvalido: true };
}

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class LoginComponent {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  /** Por qué se cerró la sesión; se muestra una sola vez y se puede cerrar. */
  protected readonly motivoCierre = signal<{ titulo: string; detalle: string } | null>(null);
  private readonly campoNumero = viewChild<ElementRef<HTMLInputElement>>('campoNumero');
  private readonly campoClave = viewChild<ElementRef<HTMLInputElement>>('campoClave');

  protected readonly form = new FormGroup({
    numero: new FormControl('', { nonNullable: true, validators: [Validators.required, numeroConFormatoValido] }),
    password: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.minLength(4)] }),
    recordar: new FormControl(false, { nonNullable: true }),
  });

  protected readonly largoMaximo = LARGO_MAXIMO_NUMERO;
  protected readonly cargando = signal(false);
  protected readonly error = signal('');
  protected readonly mostrarClave = signal(false);
  protected readonly mayusculas = signal(false);

  constructor() {
    this.borrarRutAntiguo();
    const guardado = this.leerNumeroRecordado();
    if (guardado) this.form.patchValue({ numero: guardado, recordar: true });

    const motivo = this.route.snapshot.queryParamMap.get('motivo');
    if (motivo !== null) {
      if (Object.hasOwn(MOTIVOS, motivo)) this.motivoCierre.set(MOTIVOS[motivo as MotivoCierre]);
      // El motivo se quita de la dirección: así recargar, el historial del navegador o un marcador no vuelven a mostrarlo.
      void this.router.navigate([], { relativeTo: this.route, queryParams: { motivo: null }, queryParamsHandling: 'merge', replaceUrl: true });
    }
    // Cuando la persona empieza a escribir ya leyó el aviso: deja de ser necesario.
    this.form.valueChanges.pipe(takeUntilDestroyed()).subscribe(() => this.motivoCierre.set(null));
  }

  protected get numero() { return this.form.controls.numero; }
  protected get password() { return this.form.controls.password; }

  protected alEscribirNumero(valor: string): void {
    const limpio = limpiarNumeroEstudiante(valor);
    if (limpio !== valor) this.numero.setValue(limpio);
  }

  protected detectarMayusculas(evento: KeyboardEvent): void {
    this.mayusculas.set(evento.getModifierState?.('CapsLock') ?? false);
  }

  protected alternarClave(): void {
    this.mostrarClave.update(v => !v);
  }

  protected ingresar(): void {
    this.motivoCierre.set(null);
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      (this.numero.invalid ? this.campoNumero() : this.campoClave())?.nativeElement.focus();
      return;
    }
    this.cargando.set(true);
    this.error.set('');
    const { numero, password, recordar } = this.form.getRawValue();

    this.auth.login(numero, password).subscribe({
      next: () => {
        this.guardarNumeroRecordado(recordar ? numero : null);
        // Se lee el perfil para decidir a qué inicio ir según el rol.
        this.auth.me().subscribe({
          next: usuario => {
            void this.router.navigate([usuario.rol?.nombre === 'Docente' ? '/docente/dashboard' : '/alumno/dashboard']);
          },
          error: () => {
            this.auth.logout();
            this.error.set('No se pudo obtener el perfil. Intenta nuevamente.');
            this.cargando.set(false);
          },
        });
      },
      error: err => {
        this.error.set(err.status === 401
          ? 'Número de estudiante o contraseña incorrectos.'
          : 'No pudimos conectar con el servidor. Inténtalo de nuevo en unos minutos.');
        this.cargando.set(false);
        this.password.reset('');
        this.campoClave()?.nativeElement.focus();
      },
    });
  }

  // Solo se recuerda el número de estudiante (nunca la contraseña) y únicamente si la persona lo pide.
  private leerNumeroRecordado(): string {
    try { return localStorage.getItem(CLAVE_NUMERO_RECORDADO) ?? ''; } catch { return ''; }
  }

  private guardarNumeroRecordado(numero: string | null): void {
    try {
      if (numero) localStorage.setItem(CLAVE_NUMERO_RECORDADO, numero);
      else localStorage.removeItem(CLAVE_NUMERO_RECORDADO);
    } catch { /* almacenamiento no disponible: se ignora */ }
  }

  private borrarRutAntiguo(): void {
    try { localStorage.removeItem(CLAVE_RUT_ANTIGUA); } catch { /* se ignora */ }
  }
}
