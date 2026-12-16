import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { InstrumentoMotivacion, ResultadoMotivacion } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

export interface OpcionCarga { id: number; texto: string }

/** Carga de un cuestionario de motivación: plantilla CSV → archivo → revisar → importar (mismo ritmo que las respuestas en papel). */
@Component({
  selector: 'app-motivacion-carga',
  imports: [FormsModule, StatusPillComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="bloque" [attr.aria-labelledby]="'t-' + instrumento()">
      <h2 [id]="'t-' + instrumento()">{{ titulo() }}</h2>
      <p class="ayuda">{{ ayuda() }}</p>
      @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }
      <label>{{ etiqueta() }}
        <select class="field" [ngModel]="elegido()" (ngModelChange)="elegir($event)" [name]="'sel' + instrumento()">
          <option [ngValue]="null">Elegir…</option>
          @for (o of opciones(); track o.id) { <option [ngValue]="o.id">{{ o.texto }}</option> }
        </select>
      </label>
      <div class="campos">
        <div><button type="button" class="btn btn-secondary" [disabled]="elegido() === null" (click)="descargar()">Descargar plantilla</button></div>
        <label>Archivo llenado (.csv)
          <input class="field" type="file" accept=".csv,text/csv" [disabled]="elegido() === null" (change)="leerArchivo($event)" />
        </label>
      </div>
      <label>O pega aquí el contenido
        <textarea class="field" rows="3" [ngModel]="texto()" (ngModelChange)="cambiar($event)" [name]="'txt' + instrumento()"></textarea>
      </label>
      <div class="acciones">
        <button type="button" class="btn btn-secondary" [disabled]="!puedeRevisar() || ocupado()" (click)="enviar(false)">Revisar</button>
        <button type="button" class="btn btn-primary" [disabled]="!puedeImportar() || ocupado()" (click)="enviar(true)">Importar</button>
      </div>

      @if (vista(); as v) {
        <p class="resumen" role="status">
          <strong>{{ v.aplicado ? 'Importado' : 'Vista previa' }}:</strong>
          {{ v.resumen.nuevos }} {{ v.resumen.nuevos === 1 ? 'estudiante nuevo' : 'estudiantes nuevos' }}
          @if (v.resumen.reemplazos) { · {{ v.resumen.reemplazos }} {{ v.resumen.reemplazos === 1 ? 'se reemplaza' : 'se reemplazan' }} }
          @if (v.resumen.sin_respuestas) { · {{ v.resumen.sin_respuestas }} sin respuestas (no se importan) }
          @if (v.resumen.con_error) { · {{ v.resumen.con_error }} con error (no se importan) }
        </p>
        <div class="tabla-marco">
          <table class="tabla tabla-apilada">
            <caption class="sr-only">Filas del archivo de {{ titulo() }}</caption>
            <thead><tr><th scope="col">Línea</th><th scope="col">N.º</th><th scope="col">Nombre</th><th scope="col">Qué pasará</th></tr></thead>
            <tbody>
              @for (f of v.filas; track f.linea) {
                <tr>
                  <td class="num" data-etiqueta="Línea">{{ f.linea }}</td>
                  <td class="num" data-etiqueta="N.º">{{ f.numero || '—' }}</td>
                  <th scope="row" class="nombre">{{ f.nombre || '—' }}</th>
                  <td data-etiqueta="Qué pasará">
                    <app-status-pill [texto]="textoEstado(f.estado, v.aplicado)" [tono]="f.estado === 'error' ? 'danger' : f.estado === 'sin_respuestas' ? 'warning' : f.estado === 'nuevo' ? 'success' : 'neutral'" />
                    @for (e of f.errores; track e) { <span class="aviso-error">{{ e }}</span> }
                    @for (a of f.avisos; track a) { <span class="ayuda">{{ a }}</span> }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
        @if (v.resumen.con_error && !v.aplicado) { <p class="ayuda">Las filas con error no se importan: corrígelas en el archivo y vuelve a subirlo.</p> }
      }
    </section>
  `,
  styles: `
    .bloque { display: grid; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .bloque h2 { margin: 0; font-size: var(--step-1); }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-s); align-items: end; }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    input[type='file'] { width: 100%; max-width: 100%; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .ayuda { margin: 0; color: var(--color-ink-muted); font-size: var(--step--1); }
    .resumen { margin: 0; }
    .mensaje { margin: 0; color: var(--color-success-ink); }
    .aviso-error { margin: 0; color: var(--color-danger-ink); }
    td .aviso-error, td .ayuda { display: block; margin: var(--space-3xs) 0 0; font-size: 0.8125rem; }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
  `,
})
export class MotivacionCargaComponent {
  private readonly api = inject(AdminService);

  readonly instrumento = input.required<InstrumentoMotivacion>();
  readonly titulo = input.required<string>();
  readonly ayuda = input.required<string>();
  readonly etiqueta = input.required<string>();
  readonly opciones = input.required<OpcionCarga[]>();

  protected readonly elegido = signal<number | null>(null);
  protected readonly texto = signal('');
  protected readonly vista = signal<ResultadoMotivacion | null>(null);
  protected readonly puedeImportar = signal(false);
  protected readonly ocupado = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly puedeRevisar = computed(() => this.elegido() !== null && !!this.texto().trim());

  protected textoEstado(estado: string, aplicado: boolean): string {
    switch (estado) {
      case 'nuevo': return aplicado ? 'Importado' : 'Se importará';
      case 'reemplaza': return aplicado ? 'Reemplazado' : 'Se reemplazará';
      case 'sin_respuestas': return 'Sin respuestas';
      default: return 'Con error';
    }
  }

  private motivo(err: unknown, por: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : por;
  }

  protected elegir(id: number | null): void {
    this.elegido.set(id);
    this.cambiar('');
    this.mensaje.set('');
  }

  protected descargar(): void {
    const id = this.elegido();
    if (id === null) return;
    this.api.plantillaMotivacion(this.instrumento(), id).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${this.instrumento().toLowerCase()}-plantilla.csv`;
        a.click();
        URL.revokeObjectURL(url);
        this.mensaje.set('Plantilla descargada. Ábrela con Excel, anota del 1 al 5 en cada ítem y vuelve a subirla.');
        this.falla.set('');
      },
      error: err => this.falla.set(this.motivo(err, 'No se pudo descargar la plantilla.')),
    });
  }

  protected async leerArchivo(ev: Event): Promise<void> {
    const archivo = (ev.target as HTMLInputElement).files?.[0];
    if (!archivo) return;
    const bytes = await archivo.arrayBuffer();
    let texto: string;
    try { texto = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
    catch { texto = new TextDecoder('windows-1252').decode(bytes); }
    this.cambiar(texto);
  }

  protected cambiar(texto: string): void {
    this.texto.set(texto);
    this.vista.set(null);
    this.puedeImportar.set(false);
  }

  protected enviar(aplicar: boolean): void {
    const id = this.elegido();
    if (id === null) return;
    this.falla.set('');
    this.mensaje.set('');
    this.ocupado.set(true);
    this.api.importarMotivacion(this.instrumento(), id, this.texto(), aplicar).subscribe({
      next: r => {
        this.ocupado.set(false);
        this.vista.set(r);
        this.puedeImportar.set(!aplicar && r.resumen.nuevos + r.resumen.reemplazos > 0);
        if (aplicar) this.mensaje.set('Respuestas importadas. Ya puedes verlas en «Resultados».');
      },
      error: err => { this.ocupado.set(false); this.puedeImportar.set(false); this.falla.set(this.motivo(err, aplicar ? 'No se pudo importar.' : 'No se pudo revisar el archivo.')); },
    });
  }
}
