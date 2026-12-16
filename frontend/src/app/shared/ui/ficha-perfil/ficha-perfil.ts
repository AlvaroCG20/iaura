import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { Usuario } from '../../../core/models/usuario.model';
import { StatusPillComponent } from '../status-pill/status-pill';

/** Ficha de identidad de la persona usuaria (compartida por docente y estudiante). */
@Component({
  selector: 'app-ficha-perfil',
  imports: [StatusPillComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <article class="ficha" aria-labelledby="perfil-nombre">
      <header>
        <span class="avatar" aria-hidden="true">{{ iniciales() }}</span>
        <div>
          <h2 id="perfil-nombre">{{ usuario().nombre_usuario }}</h2>
          <span class="chip">{{ usuario().rol?.nombre }}</span>
        </div>
      </header>
      <dl>
        <div><dt>Número de estudiante</dt><dd class="num">{{ usuario().numero_estudiante }}</dd></div>
        <div><dt>Correo electrónico</dt><dd>{{ usuario().email || 'No registrado' }}</dd></div>
        <div><dt>Estado de la cuenta</dt><dd><app-status-pill [texto]="usuario().activo ? 'Activa' : 'Inactiva'" [tono]="usuario().activo ? 'success' : 'neutral'" /></dd></div>
      </dl>
    </article>
  `,
  styles: `
    :host { display: block; }
    .ficha { padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); box-shadow: var(--shadow-sm); }
    header { display: flex; align-items: center; gap: var(--space-s); padding-bottom: var(--space-m); border-bottom: 1px solid var(--color-border); }
    .avatar { display: grid; place-items: center; width: 4rem; height: 4rem; border-radius: var(--radius-pill); background: var(--color-primary); color: var(--color-on-primary); font-size: var(--step-1); font-weight: 700; }
    h2 { margin-bottom: var(--space-3xs); font-size: var(--step-2); }
    dl { display: grid; gap: var(--space-s); margin: var(--space-m) 0 0; }
    dl div { display: grid; grid-template-columns: minmax(8rem, 12rem) 1fr; gap: var(--space-s); align-items: center; }
    dt { color: var(--color-ink-muted); font-size: 0.875rem; }
    dd { margin: 0; font-weight: 500; }
    @media (max-width: 36rem) { dl div { grid-template-columns: 1fr; gap: 0; } }
  `,
})
export class FichaPerfilComponent {
  readonly usuario = input.required<Usuario>();
  protected readonly iniciales = computed(() => {
    const partes = this.usuario().nombre_usuario.trim().split(/\s+/);
    return (partes.length > 1 ? partes[0][0] + partes[1][0] : partes[0][0]).toUpperCase();
  });
}
