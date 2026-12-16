import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ResultadoPapel } from '../../../core/models/admin.model';
import { PruebaPapelDetalle } from '../../../core/models/prueba-papel.model';
import { DocenteService } from '../../../core/services/docente.service';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';

/** Subir las respuestas de una prueba en papel, paso a paso: descargar, anotar, subir, revisar y confirmar. */
@Component({
  selector: 'app-docente-prueba-papel-detalle',
  imports: [RouterLink, PageHeaderComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      @if (error()) {
        <app-error-state mensaje="No pudimos cargar esta prueba. Puede que no sea de tus cursos." (reintentar)="cargar()" />
      } @else if (detalle(); as d) {
        <app-page-header [titulo]="d.actividad" [subtitulo]="d.curso + ' · Prueba en papel'"
          [migajas]="[{ label: 'Pruebas en papel', link: '/docente/papel' }, { label: d.actividad }]" />

        <section class="estado" aria-label="Estado de la prueba">
          <p class="avance"><strong>{{ d.con_respuestas }} de {{ d.matriculados }}</strong> estudiantes con respuestas subidas</p>
          @if (d.resultados_listos) {
            <app-status-pill texto="Resultados listos" tono="success" />
            <span class="enlaces">
              <a class="btn btn-secondary btn-sm" [routerLink]="['/docente/sesiones', d.id_sesion, 'resumen']">Ver resultados</a>
              <a class="btn btn-secondary btn-sm" [routerLink]="['/docente/sesiones', d.id_sesion, 'calificaciones']">Ver notas</a>
            </span>
          } @else {
            <app-status-pill texto="Falta subir respuestas" tono="warning" />
          }
        </section>

        <ol class="pasos">
          <li class="paso">
            <span class="n-paso" aria-hidden="true">1</span>
            <div class="cuerpo">
              <h2>Descarga la planilla</h2>
              <p>Es un archivo de Excel (.csv) que ya trae a los {{ d.matriculados }} estudiantes del curso, con su número y su nombre, y una columna por pregunta:
                <strong>P1, P2… P{{ d.n_preguntas }}</strong>, en el mismo orden de la prueba.</p>
              <button type="button" class="btn btn-secondary" (click)="descargar()">Descargar planilla</button>
            </div>
          </li>

          <li class="paso">
            <span class="n-paso" aria-hidden="true">2</span>
            <div class="cuerpo">
              <h2>Anota las respuestas en la planilla</h2>
              <p>Ábrela con Excel. En cada pregunta escribe la <strong>letra que marcó el estudiante</strong>. Así debe quedar:</p>
              <div class="tabla-marco">
                <table class="tabla ejemplo">
                  <caption class="sr-only">Ejemplo de planilla completada</caption>
                  <thead><tr><th scope="col">Número de estudiante</th><th scope="col">Nombre completo</th><th scope="col">P1</th><th scope="col">P2</th><th scope="col">P3</th><th scope="col">¿Qué significa?</th></tr></thead>
                  <tbody>
                    <tr><td>1001</td><td>Ana Pérez</td><td class="celda">B</td><td class="celda">A</td><td class="celda">C</td><td>Marcó B, A y C.</td></tr>
                    <tr><td>1002</td><td>Luis Soto</td><td class="celda">D</td><td class="celda vacia"></td><td class="celda">A</td><td>Dejó la P2 sin responder: celda vacía.</td></tr>
                    <tr><td>1003</td><td>Rosa Díaz</td><td class="celda vacia"></td><td class="celda vacia"></td><td class="celda vacia"></td><td>No vino o no entregó: fila vacía (no se sube).</td></tr>
                  </tbody>
                </table>
              </div>
              <ul class="reglas">
                <li>Usa solo la letra: <strong>A, B, C o D</strong> (también sirve 1, 2, 3 o 4). Con mayúscula o minúscula.</li>
                <li><strong>No cambies</strong> los números de estudiante ni los títulos de las columnas.</li>
                <li>Al guardar, elige el formato <strong>«CSV (delimitado por comas)»</strong> o «CSV UTF-8». Es el mismo tipo de archivo que descargaste.</li>
                <li>Puedes subir solo una parte del curso y completar el resto después.</li>
              </ul>
            </div>
          </li>

          <li class="paso">
            <span class="n-paso" aria-hidden="true">3</span>
            <div class="cuerpo">
              <h2>Sube el archivo</h2>
              <p>Cuando lo elijas, lo revisamos al tiro. <strong>Todavía no se guarda nada.</strong></p>
              <label class="subir">
                <span class="btn btn-secondary">Elegir archivo (.csv)</span>
                <input type="file" accept=".csv,text/csv" (change)="leerArchivo($event)" />
              </label>
              @if (archivo()) { <p class="archivo">Archivo elegido: <strong>{{ archivo() }}</strong></p> }
              @if (ocupado() && !vista()) { <p class="ayuda" role="status">Revisando el archivo…</p> }
              @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }
            </div>
          </li>

          <li class="paso">
            <span class="n-paso" aria-hidden="true">4</span>
            <div class="cuerpo">
              <h2>Revisa y confirma</h2>
              @if (!vista()) {
                <p class="ayuda">Aquí verás qué pasará con cada estudiante antes de guardar.</p>
              } @else {
                @let v = vista()!;
                <p class="resumen" role="status">
                  @if (v.aplicado) { <strong>Listo:</strong> } @else { <strong>Esto es lo que pasará:</strong> }
                  {{ v.resumen.nuevos }} {{ v.resumen.nuevos === 1 ? 'estudiante nuevo' : 'estudiantes nuevos' }}
                  @if (v.resumen.reemplazos) { · {{ v.resumen.reemplazos }} {{ v.resumen.reemplazos === 1 ? 'se reemplaza' : 'se reemplazan' }} }
                  @if (v.resumen.sin_respuestas) { · {{ v.resumen.sin_respuestas }} sin respuestas (no se suben) }
                  @if (v.resumen.con_error) { · {{ v.resumen.con_error }} con error (no se suben) }
                </p>
                <div class="tabla-marco">
                  <table class="tabla tabla-apilada">
                    <caption class="sr-only">Revisión del archivo</caption>
                    <thead><tr><th scope="col">Fila</th><th scope="col">N.º</th><th scope="col">Estudiante</th><th scope="col">Correctas</th><th scope="col">Qué pasará</th></tr></thead>
                    <tbody>
                      @for (f of v.filas; track f.linea) {
                        <tr>
                          <td class="num" data-etiqueta="Fila">{{ f.linea }}</td>
                          <td class="num" data-etiqueta="N.º">{{ f.numero || '—' }}</td>
                          <th scope="row" class="nombre" data-etiqueta="Estudiante">{{ f.nombre || '—' }}</th>
                          <td class="num" data-etiqueta="Correctas">{{ f.correctas === null ? '—' : f.correctas + ' de ' + f.total }}</td>
                          <td data-etiqueta="Qué pasará">
                            <div class="que-pasara">
                              <app-status-pill [texto]="textoEstado(f.estado, v.aplicado)" [tono]="tono(f.estado)" />
                              @for (e of f.errores; track e) { <span class="aviso-error">{{ e }}</span> }
                              @for (a of f.avisos; track a) { <span class="ayuda">{{ a }}</span> }
                            </div>
                          </td>
                        </tr>
                      }
                    </tbody>
                  </table>
                </div>
                @if (!v.aplicado) {
                  @if (v.resumen.con_error) {
                    <p class="ayuda">Las filas con error <strong>no se suben</strong>. Puedes confirmar igual para subir las demás, o corregir el archivo y elegirlo otra vez.</p>
                  }
                  @if (puedeConfirmar()) {
                    <p class="ayuda">Al confirmar, los resultados se calculan y quedan disponibles para ti y para tus estudiantes: <strong>cada estudiante podrá ver su resultado en su cuenta</strong>.</p>
                  } @else {
                    <p class="aviso-error">No hay nada que subir: corrige el archivo y elígelo de nuevo.</p>
                  }
                  <div class="acciones">
                    <button type="button" class="btn btn-primary" [disabled]="!puedeConfirmar() || ocupado()" (click)="confirmar()">Confirmar y subir las respuestas</button>
                    <button type="button" class="btn btn-ghost" [disabled]="ocupado()" (click)="descartar()">Cancelar</button>
                  </div>
                } @else {
                  <div class="exito" role="status">
                    <p><strong>Las respuestas se subieron y los resultados ya están calculados.</strong></p>
                    <div class="acciones">
                      <a class="btn btn-primary" [routerLink]="['/docente/sesiones', d.id_sesion, 'resumen']">Ver resultados</a>
                      <a class="btn btn-secondary" [routerLink]="['/docente/sesiones', d.id_sesion, 'calificaciones']">Ver notas</a>
                      <button type="button" class="btn btn-ghost" (click)="descartar()">Subir otro archivo</button>
                    </div>
                  </div>
                }
              }
            </div>
          </li>
        </ol>

        <section class="bloque" aria-labelledby="t-est">
          <h2 id="t-est">Estudiantes del curso</h2>
          <p class="ayuda">Así va la carga. Quien aparece «Sin respuestas» no se tomará en cuenta en los resultados.</p>
          <div class="tabla-marco">
            <table class="tabla tabla-apilada">
              <caption class="sr-only">Estudiantes del curso y su estado</caption>
              <thead><tr><th scope="col">N.º</th><th scope="col">Estudiante</th><th scope="col">Correctas</th><th scope="col">Estado</th></tr></thead>
              <tbody>
                @for (e of d.estudiantes; track e.numero_estudiante) {
                  <tr>
                    <td class="num" data-etiqueta="N.º">{{ e.numero_estudiante }}</td>
                    <th scope="row" class="nombre" data-etiqueta="Estudiante">{{ e.nombre }}</th>
                    <td class="num" data-etiqueta="Correctas">{{ e.correctas === null ? '—' : e.correctas + ' de ' + e.total }}</td>
                    <td data-etiqueta="Estado"><app-status-pill [texto]="e.subio ? 'Respuestas subidas' : 'Sin respuestas'" [tono]="e.subio ? 'success' : 'neutral'" /></td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>

        <section class="bloque" aria-labelledby="t-faq">
          <h2 id="t-faq">Preguntas frecuentes</h2>
          <details>
            <summary>Me equivoqué al anotar a un estudiante. ¿Qué hago?</summary>
            <p>Corrige su fila y sube el archivo otra vez. Sus respuestas anteriores se <strong>reemplazan</strong> por las nuevas. Puedes subir un archivo con solo esa fila: los demás estudiantes no cambian.</p>
          </details>
          <details>
            <summary>¿Puedo subir por partes?</summary>
            <p>Sí. Cada vez que subes y confirmas, los resultados se vuelven a calcular con todo lo que haya hasta ese momento.</p>
          </details>
          <details>
            <summary>¿Qué pasa con quien no vino o no entregó?</summary>
            <p>Deja toda su fila vacía. No se sube y no cuenta en los promedios ni en el logro del curso.</p>
          </details>
          <details>
            <summary>¿Y si un estudiante dejó una pregunta sin responder?</summary>
            <p>Deja esa celda vacía. Queda como «en blanco» y cuenta como no lograda.</p>
          </details>
          <details>
            <summary>Me sale un error en una fila.</summary>
            <p>Lee el mensaje de esa fila. Lo más común es una letra que no existe (por ejemplo E en una pregunta de 4 alternativas) o un número de estudiante cambiado. Corrígelo en el archivo y elígelo de nuevo.</p>
          </details>
          <details>
            <summary>¿Dónde veo las notas?</summary>
            <p>En «Ver notas», después de subir las respuestas. Ahí puedes ajustar la exigencia de la escala y descargar el listado.</p>
          </details>
        </section>
      } @else {
        <app-skeleton variante="row" [cantidad]="4" />
      }
    </div>
  `,
  styles: `
    .estado { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-s) var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .avance { margin: 0; }
    .enlaces { display: flex; flex-wrap: wrap; gap: var(--space-2xs); margin-left: auto; }
    .pasos { display: grid; gap: var(--space-s); margin: 0 0 var(--space-m); padding: 0; list-style: none; }
    .paso { display: grid; grid-template-columns: 2.25rem minmax(0, 1fr); gap: var(--space-s); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .n-paso { display: grid; place-items: center; width: 2.25rem; height: 2.25rem; border-radius: 50%; background: var(--color-primary); color: #fff; font-weight: 700; }
    .cuerpo { display: grid; gap: var(--space-xs); min-width: 0; align-content: start; }
    .cuerpo h2, .bloque h2 { margin: 0; font-size: var(--step-1); }
    .cuerpo p { margin: 0; }
    .cuerpo .btn { justify-self: start; }
    .ejemplo th, .ejemplo td { font-size: 0.8125rem; }
    .celda { min-width: 2.25rem; text-align: center; font-weight: 700; }
    .vacia { background: color-mix(in srgb, var(--color-border) 35%, transparent); }
    .reglas { display: grid; gap: var(--space-3xs); margin: 0; padding-left: var(--space-m); color: var(--color-ink-muted); }
    .reglas strong { color: var(--color-ink); }
    .subir { position: relative; display: inline-flex; width: fit-content; cursor: pointer; }
    .subir input { position: absolute; width: 1px; height: 1px; opacity: 0; }
    .subir:focus-within .btn { outline: 2px solid var(--color-focus); outline-offset: 2px; }
    .archivo, .resumen { margin: 0; }
    .ayuda { color: var(--color-ink-muted); font-size: var(--step--1); }
    .aviso-error { color: var(--color-danger-ink); }
    td .aviso-error, td .ayuda { display: block; margin: var(--space-3xs) 0 0; font-size: 0.8125rem; }
    .que-pasara { display: grid; justify-items: start; gap: var(--space-3xs); min-width: 0; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-2xs); }
    .exito { display: grid; gap: var(--space-xs); padding: var(--space-s); border: 1px solid var(--color-success-ink); border-radius: var(--radius-card); color: var(--color-ink); }
    .exito p { margin: 0; color: var(--color-success-ink); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .bloque { display: grid; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .bloque .ayuda { margin: 0; }
    details { border-top: 1px solid var(--color-border); padding-top: var(--space-2xs); }
    summary { cursor: pointer; font-weight: 600; }
    details p { margin: var(--space-2xs) 0 0; color: var(--color-ink-muted); }
    @media (max-width: 40rem) { .paso { grid-template-columns: 1fr; } }
  `,
})
export class DocentePruebaPapelDetalleComponent {
  private readonly docente = inject(DocenteService);
  private readonly idSesion = Number(inject(ActivatedRoute).snapshot.paramMap.get('id'));

  protected readonly detalle = signal<PruebaPapelDetalle | null>(null);
  protected readonly error = signal(false);
  protected readonly archivo = signal('');
  protected readonly texto = signal('');
  protected readonly vista = signal<ResultadoPapel | null>(null);
  protected readonly ocupado = signal(false);
  protected readonly falla = signal('');
  protected readonly puedeConfirmar = computed(() => {
    const v = this.vista();
    return !!v && !v.aplicado && v.resumen.nuevos + v.resumen.reemplazos > 0;
  });

  constructor() {
    this.cargar();
  }

  protected cargar(): void {
    this.error.set(false);
    this.docente.getPruebaPapel(this.idSesion).subscribe({
      next: d => this.detalle.set(d),
      error: () => this.error.set(true),
    });
  }

  protected textoEstado(estado: string, aplicado: boolean): string {
    switch (estado) {
      case 'nuevo': return aplicado ? 'Subido' : 'Se subirá';
      case 'reemplaza': return aplicado ? 'Reemplazado' : 'Se reemplazará';
      case 'sin_respuestas': return 'Sin respuestas';
      default: return 'Con error';
    }
  }

  protected tono(estado: string): 'success' | 'warning' | 'danger' | 'neutral' {
    return estado === 'error' ? 'danger' : estado === 'sin_respuestas' ? 'warning' : estado === 'nuevo' ? 'success' : 'neutral';
  }

  private motivo(err: unknown, por: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : por;
  }

  protected descargar(): void {
    this.docente.plantillaPapel(this.idSesion).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `respuestas-papel-${this.detalle()?.codigo ?? this.idSesion}.csv`;
        a.click();
        URL.revokeObjectURL(url);
        this.falla.set('');
      },
      error: err => this.falla.set(this.motivo(err, 'No se pudo descargar la planilla.')),
    });
  }

  protected async leerArchivo(ev: Event): Promise<void> {
    const input = ev.target as HTMLInputElement;
    const archivo = input.files?.[0];
    if (!archivo) return;
    const bytes = await archivo.arrayBuffer();
    let texto: string;
    try { texto = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
    catch { texto = new TextDecoder('windows-1252').decode(bytes); } // Excel a veces guarda así: se conservan las tildes
    input.value = ''; // permite elegir el mismo archivo otra vez después de corregirlo
    this.archivo.set(archivo.name);
    this.texto.set(texto);
    this.revisar();
  }

  private revisar(): void {
    this.falla.set('');
    this.vista.set(null);
    this.ocupado.set(true);
    this.docente.importarPapel(this.idSesion, this.texto(), false).subscribe({
      next: r => { this.ocupado.set(false); this.vista.set(r); },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudo revisar el archivo. Revisa que sea la planilla que descargaste.')); },
    });
  }

  protected confirmar(): void {
    this.falla.set('');
    this.ocupado.set(true);
    this.docente.importarPapel(this.idSesion, this.texto(), true).subscribe({
      next: r => { this.ocupado.set(false); this.vista.set(r); this.cargar(); },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivo(err, 'No se pudieron subir las respuestas. Inténtalo de nuevo.')); },
    });
  }

  protected descartar(): void {
    this.vista.set(null);
    this.archivo.set('');
    this.texto.set('');
    this.falla.set('');
  }
}
