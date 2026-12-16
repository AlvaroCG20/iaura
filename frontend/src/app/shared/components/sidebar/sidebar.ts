import { ChangeDetectionStrategy, Component, ElementRef, computed, effect, inject, input, signal, viewChild, viewChildren } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { catchError, of } from 'rxjs';
import { AuthService } from '../../../core/services/auth.service';
import { PermisosService } from '../../../core/services/permisos.service';
import { IconComponent } from '../../ui/icon/icon';
import { NombreIcono } from '../../ui/icon/iconos';

export interface NavItem {
  etiqueta: string;
  ruta: string;
  icono: NombreIcono;
  exacto?: boolean;
  /** Marca corta junto al nombre (p. ej. «Beta» para una sección en prueba). */
  insignia?: string;
  /** Solo se muestra al usuario autorizado para contextualizar. */
  soloContextualizador?: boolean;
  /** Solo se muestra a quien el servidor marca como administrador. */
  soloAdmin?: boolean;
}

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink, RouterLinkActive, IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.css',
  host: { '(document:keydown.escape)': 'cerrar(true)' },
})
export class SidebarComponent {
  readonly items = input.required<NavItem[]>();
  readonly subtitulo = input.required<string>();
  readonly perfilRuta = input.required<string>();

  private readonly auth = inject(AuthService);
  private readonly permisos = inject(PermisosService);

  protected readonly usuario = toSignal(this.auth.me().pipe(catchError(() => of(null))), { initialValue: null });
  private readonly puedeContextualizar = toSignal(this.permisos.puedeContextualizar(), { initialValue: false });
  private readonly esAdmin = toSignal(this.permisos.esAdministrador(), { initialValue: false });

  protected readonly visibles = computed(() =>
    this.items().filter(item => (!item.soloContextualizador || this.puedeContextualizar()) && (!item.soloAdmin || this.esAdmin())));

  protected readonly iniciales = computed(() => {
    const partes = (this.usuario()?.nombre_usuario ?? '').trim().split(/\s+/).filter(Boolean);
    if (!partes.length) return '?';
    return (partes.length > 1 ? partes[0][0] + partes[1][0] : partes[0][0]).toUpperCase();
  });

  protected readonly abierto = signal(false);
  private readonly botonMenu = viewChild<ElementRef<HTMLButtonElement>>('botonMenu');
  private readonly enlaces = viewChildren<ElementRef<HTMLAnchorElement>>('enlace');

  constructor() {
    // Al abrir el menú móvil el foco pasa al primer enlace; al cerrarlo vuelve al botón.
    effect(() => {
      if (this.abierto()) queueMicrotask(() => this.enlaces()[0]?.nativeElement.focus());
    });
  }

  protected alternar(): void {
    if (this.abierto()) this.cerrar(true);
    else this.abierto.set(true);
  }

  protected cerrar(devolverFoco = false): void {
    if (!this.abierto()) return;
    this.abierto.set(false);
    if (devolverFoco) this.botonMenu()?.nativeElement.focus();
  }

  protected cerrarSesion(): void {
    this.auth.logout();
  }
}
