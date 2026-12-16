import { ChangeDetectionStrategy, Component, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { ResultadoPapel } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

/** Respuestas de una prueba en papel: se descarga la plantilla, se anotan las letras, se sube y se revisa antes de importar. */
@Component({
  selector: 'app-respuestas-papel',
  imports: [FormsModule, StatusPillComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="bloque" aria-labelledby="t-papel">
      <h2 id="t-papel">Respuestas de la prueba en papel</h2>
      <ol class="pasos">
        <li>Descarga la plantilla: trae a los estudiantes del curso y una columna por pregunta (P1, P2…).</li>
        <li>Anota en cada celda la <strong>letra</strong> que marcó el estudiante (A, B, C o D). Si la dejó en blanco, deja la celda vacía.</li>
        <li>Súbela, revisa lo que va a pasar y confirma. Quien no tenga ninguna respuesta se trata como que no participó.</li>
      </ol>
      <p class="ayuda">En papel no se miden tiempos ni recorrido: los resultados muestran solo el logro por pregunta y por objetivo.
        Cuando termines de importar, usa «Cerrar ahora» para calcular las estadísticas del curso. Si importas de nuevo a alguien, se reemplazan sus respuestas.</p>
      @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }
      <div class="campos">
        <div><button type="button" class="btn btn-secondary" (click)="descargar()">Descargar plantilla</button></div>
        <label>Archivo llenado (.csv)
          <input class="field" type="file" accept=".csv,text/csv" (change)="leerArchivo($event)" />
        </label>
      </div>
      <label>O pega aquí el contenido
        <textarea class="field" rows="4" [ngModel]="texto()" (ngModelChange)="cambiar($event)" name="textoPapel" placeholder="Número de estudiante;Nombre completo;P1;P2;P3"></textarea>
      </label>
      <div class="acciones">
        <button type="button" class="btn btn-secondary" [disabled]="!texto().trim() || ocupado()" (click)="revisar()">Revisar</button>
        <button type="button" class="btn btn-primary" [disabled]="!puedeImportar() || ocupado()" (click)="importar()">Importar</button>
      </div>

      @if (vista(); as v) {
        <p class="resumen" role="status">
          <strong>{{ v.aplicado ? 'Importado' : 'Vista previa' }}:</strong>
          {{ v.resumen.nuevos }} {{ v.resumen.nuevos === 1 ? 'estudiante nuevo' : 'estudiantes nuevos' }}
          @if (v.resumen.reemplazos) { · {{ v.resumen.reemplazos }} se {{ v.resumen.reemplazos === 1 ? 'reemplaza' : 'reemplazan' }} }
          @if (v.resumen.sin_respuestas) { · {{ v.resumen.sin_respuestas }} sin respuestas (no se importan) }
          @if (v.resumen.con_error) { · {{ v.resumen.con_error }} con error (no se importan) }
        </p>
        <div class="tabla-marco">
          <table class="tabla tabla-apilada">
            <caption class="sr-only">Filas del archivo de respuestas en papel</caption>
            <thead><tr><th scope="col">Línea</th><th scope="col">N.º</th><th scope="col">Nombre</th><th scope="col">Correctas</th><th scope="col">Qué pasará</th></tr></thead>
            <tbody>
              @for (f of v.filas; track f.linea) {
                <tr>
                  <td class="num" data-etiqueta="Línea">{{ f.linea }}</td>
                  <td class="num" data-etiqueta="N.º">{{ f.numero || '—' }}</td>
                  <th scope="row" class="nombre">{{ f.nombre || '—' }}</th>
                  <td class="num" data-etiqueta="Correctas">{{ f.correctas === null ? '—' : f.correctas + ' de ' + f.total }}</td>
                  <td data-etiqueta="Qué pasará">
                    <app-status-pill [texto]="texto_estado(f.estado, v.aplicado)" [tono]="f.estado === 'error' ? 'danger' : f.estado === 'sin_respuestas' ? 'warning' : f.estado === 'nuevo' ? 'success' : 'neutral'" />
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
    .pasos { margin: 0; padding-left: var(--space-m); color: var(--color-ink-muted); }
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
export class RespuestasPapelComponent {
  private readonly api = inject(AdminService);

  readonly idSesion = input.required<number>();
  readonly importado = output<void>();

  protected readonly texto = signal('');
  protected readonly vista = signal<ResultadoPapel | null>(null);
  protected readonly puedeImportar = signal(false);
  protected readonly ocupado = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');

  protected texto_estado(estado: string, aplicado: boolean): string {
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

  protected descargar(): void {
    this.api.plantillaPapel(this.idSesion()).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `respuestas-papel-sala-${this.idSesion()}.csv`;
        a.click();
        URL.revokeObjectURL(url);
        this.mensaje.set('Plantilla descargada. Ábrela con Excel, anota las letras y vuelve a subirla.');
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
    catch { texto = new TextDecoder('windows-1252').decode(bytes); } // Excel a veces guarda así: se conservan las tildes
    this.cambiar(texto);
  }

  protected cambiar(texto: string): void {
    this.texto.set(texto);
    this.vista.set(null);
    this.puedeImportar.set(false);
  }

  protected revisar(): void {
    this.falla.set('');
    this.mensaje.set('');
    this.ocupado.set(true);
    this.api.importarPapel(this.idSesion(), this.texto(), false).subscribe({
      next: r => { this.ocupado.set(false); this.vista.set(r); this.puedeImportar.set(r.resumen.nuevos + r.resumen.reemplazos > 0); },
      error: err => { this.ocupado.set(false); this.puedeImportar.set(false); this.falla.set(this.motivo(err, 'No se pudo revisar el archivo.')); },
    });
  }

  protected importar(): void {
    this.falla.set('');
    this.ocupado.set(true);
    this.api.importarPapel(this.idSesion(), this.texto(), true).subscribe({
      next: r => {
        this.ocupado.set(false);
        this.vista.set(r);
        this.puedeImportar.set(false);
        this.mensaje.set('Respuestas importadas. Cuando termines, cierra la sala para calcular las estadísticas.');
        this.importado.emit();
      },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo importar.')); },
    });
  }
}
