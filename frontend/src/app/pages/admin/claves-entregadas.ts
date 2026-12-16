import { ChangeDetectionStrategy, Component, computed, input, output, signal } from '@angular/core';
import { ClaveEntregada } from '../../core/models/admin.model';
import { IconComponent } from '../../shared/ui/icon/icon';

/** Muestra las claves recién generadas. Se ven una sola vez: el servidor solo guarda su versión cifrada. */
@Component({
  selector: 'app-claves-entregadas',
  imports: [IconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="claves" aria-labelledby="titulo-claves" role="alert">
      <header>
        <h2 id="titulo-claves">{{ titulo() }}</h2>
        <button type="button" class="btn btn-ghost btn-sm" (click)="cerrar.emit()"><app-icon name="x" [size]="14" /> Ya las guardé</button>
      </header>
      <p class="aviso"><app-icon name="triangle-alert" [size]="16" /> Anótalas o descárgalas ahora: <strong>no se podrán volver a ver</strong>. Si se pierden, se cambia la clave y se genera otra.</p>
      <div class="tabla-marco">
        <table class="tabla">
          <caption class="sr-only">Claves nuevas</caption>
          <thead><tr><th scope="col">N.º de estudiante</th><th scope="col">Nombre</th>@if (conCurso()) { <th scope="col">Curso</th> }<th scope="col">Clave</th></tr></thead>
          <tbody>
            @for (f of filas(); track f.numero_estudiante) {
              <tr><td class="num">{{ f.numero_estudiante }}</td><td>{{ f.nombre }}</td>@if (conCurso()) { <td>{{ f.curso ?? '—' }}</td> }<td><code>{{ f.clave }}</code></td></tr>
            }
          </tbody>
        </table>
      </div>
      <div class="acciones">
        <button type="button" class="btn btn-secondary btn-sm" (click)="copiar()">{{ copiado() ? 'Copiado' : 'Copiar' }}</button>
        <button type="button" class="btn btn-secondary btn-sm" (click)="descargar()"><app-icon name="download" [size]="14" /> Descargar CSV</button>
      </div>
    </section>
  `,
  styles: `
    .claves { display: grid; gap: var(--space-xs); padding: var(--space-m); border: 2px solid var(--color-warning); border-radius: var(--radius-card); background: var(--color-warning-soft); }
    header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--space-xs); }
    h2 { margin: 0; font-size: var(--step-1); }
    .aviso { display: flex; align-items: center; gap: var(--space-2xs); margin: 0; color: var(--color-warning-ink); }
    code { font-size: 1rem; font-weight: 700; letter-spacing: 0.08em; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
  `,
})
export class ClavesEntregadasComponent {
  readonly titulo = input('Claves nuevas');
  readonly filas = input.required<ClaveEntregada[]>();
  readonly cerrar = output<void>();
  protected readonly copiado = signal(false);
  protected readonly conCurso = computed(() => this.filas().some(f => !!f.curso));

  private texto(): string {
    if (this.conCurso()) {
      return ['numero_estudiante,nombre,curso,clave', ...this.filas().map(f => `${f.numero_estudiante},${f.nombre},${f.curso ?? ''},${f.clave}`)].join('\n');
    }
    return ['numero_estudiante,nombre,clave', ...this.filas().map(f => `${f.numero_estudiante},${f.nombre},${f.clave}`)].join('\n');
  }

  protected async copiar(): Promise<void> {
    try {
      await navigator.clipboard.writeText(this.texto());
      this.copiado.set(true);
    } catch {
      this.copiado.set(false);
    }
  }

  protected descargar(): void {
    const enlace = document.createElement('a');
    enlace.href = URL.createObjectURL(new Blob(['﻿' + this.texto()], { type: 'text/csv;charset=utf-8' }));
    enlace.download = 'claves.csv';
    enlace.click();
    URL.revokeObjectURL(enlace.href);
  }
}
