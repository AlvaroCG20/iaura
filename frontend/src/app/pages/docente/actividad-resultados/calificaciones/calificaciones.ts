import { ChangeDetectionStrategy, Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { Calificaciones, ESCALA_POR_DEFECTO, EscalaNotas, FilaCalificacion, formatearNota } from '../../../../core/models/calificaciones.model';
import { CalificacionesService } from '../../../../core/services/calificaciones.service';
import { ReportesService } from '../../../../core/services/reportes.service';
import { formatearPorcentaje } from '../../../../shared/charts/logro';
import { CardComponent } from '../../../../shared/ui/card/card';
import { EmptyStateComponent } from '../../../../shared/ui/empty-state/empty-state';
import { ErrorStateComponent } from '../../../../shared/ui/error-state/error-state';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';
import { StatusPillComponent } from '../../../../shared/ui/status-pill/status-pill';
import { ActividadResultadosStore } from '../actividad-resultados.store';

const ATAJOS = [50, 60, 70];

/** Notas 1,0 a 7,0 de la actividad: escala de exigencia, resumen, distribución, ajustes manuales y descarga. Solo para el docente. */
@Component({
  selector: 'app-resultados-calificaciones',
  imports: [FormsModule, CardComponent, StatusPillComponent, EmptyStateComponent, ErrorStateComponent, SkeletonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (error()) {
      <app-error-state mensaje="No pudimos cargar las calificaciones." (reintentar)="cargar()" />
    } @else if (datos() === null) {
      <app-skeleton variante="row" [cantidad]="5" />
    } @else {
      <p class="aviso">La nota se calcula con el porcentaje de logro y la escala de abajo. Es solo para ti: el estudiante no la ve y no cambia el análisis de la actividad. Quien no envió la actividad no tiene nota.</p>
      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }

      <app-card titulo="Escala de exigencia" descripcion="Con la exigencia elegida se obtiene la nota de aprobación; hacia arriba sube hasta la máxima y hacia abajo baja hasta la mínima.">
        <div class="atajos" role="group" aria-label="Exigencias frecuentes">
          @for (a of atajos; track a) {
            <button type="button" class="btn" [class.btn-primary]="borrador().exigencia === a" [class.btn-secondary]="borrador().exigencia !== a" (click)="poner('exigencia', a)">{{ a }} %</button>
          }
        </div>
        <div class="campos">
          <label>Exigencia (%)<input class="field" type="number" min="1" max="99" step="1" [ngModel]="borrador().exigencia" (ngModelChange)="poner('exigencia', $event)" name="exigencia" /></label>
          <label>Nota mínima<input class="field" type="number" min="1" max="7" step="0.1" [ngModel]="borrador().nota_min" (ngModelChange)="poner('nota_min', $event)" name="min" /></label>
          <label>Nota de aprobación<input class="field" type="number" min="1" max="7" step="0.1" [ngModel]="borrador().nota_aprob" (ngModelChange)="poner('nota_aprob', $event)" name="aprob" /></label>
          <label>Nota máxima<input class="field" type="number" min="1" max="7" step="0.1" [ngModel]="borrador().nota_max" (ngModelChange)="poner('nota_max', $event)" name="max" /></label>
          <label>Decimales
            <select class="field" [ngModel]="borrador().decimales" (ngModelChange)="poner('decimales', +$event)" name="dec"><option [ngValue]="1">1 (5,5)</option><option [ngValue]="2">2 (5,47)</option></select>
          </label>
        </div>
        <div class="acciones">
          <button type="button" class="btn btn-primary" [disabled]="!cambiada() || ocupado()" (click)="aplicar()">Aplicar escala</button>
          @if (cambiada()) { <button type="button" class="btn btn-ghost" (click)="descartar()">Descartar cambios</button> }
          @if (datos()!.es_escala_por_defecto) { <span class="ayuda">Usando la escala estándar (60 % de exigencia).</span> }
        </div>
      </app-card>

      <div class="resumen">
        <div class="dato"><span class="etq">Promedio</span><strong class="num">{{ nota(r().promedio) }}</strong></div>
        <div class="dato"><span class="etq">Aprobados</span><strong class="num">{{ r().pct_aprobados === null ? '—' : pct(r().pct_aprobados) }}</strong></div>
        <div class="dato"><span class="etq">Nota más alta</span><strong class="num">{{ nota(r().maxima) }}</strong></div>
        <div class="dato"><span class="etq">Nota más baja</span><strong class="num">{{ nota(r().minima) }}</strong></div>
        <div class="dato"><span class="etq">Con nota / sin nota</span><strong class="num">{{ r().n_con_nota }} / {{ r().n_sin_nota }}</strong></div>
      </div>

      <app-card titulo="Distribución de notas" descripcion="Cuántos estudiantes hay en cada rango.">
        <ul class="barras">
          @for (d of r().distribucion; track d.rango) {
            <li>
              <span class="rango">{{ d.rango }}</span>
              <span class="pista" aria-hidden="true"><span class="barra" [style.width.%]="ancho(d.cantidad)"></span></span>
              <strong class="num">{{ d.cantidad }}</strong>
            </li>
          }
        </ul>
      </app-card>

      <app-card titulo="Notas por estudiante">
        <div class="descarga">
          <label class="inline"><input type="checkbox" [(ngModel)]="conNumero" name="conNumero" /> Incluir número de estudiante</label>
          <button type="button" class="btn btn-secondary" [disabled]="ocupado()" (click)="descargar('xlsx')">Descargar Excel</button>
          <button type="button" class="btn btn-secondary" [disabled]="ocupado()" (click)="descargar('pdf')">Descargar PDF</button>
        </div>
        @if (!datos()!.filas.length) {
          <app-empty-state titulo="Este curso no tiene estudiantes" descripcion="Matricula estudiantes para ver sus notas." icono="users" />
        } @else {
          <div class="tabla-marco">
            <table class="tabla tabla-apilada">
              <caption class="sr-only">Notas de la actividad por estudiante</caption>
              <thead><tr><th scope="col">Estudiante</th><th scope="col" class="num-col">Logro</th><th scope="col" class="num-col">Nota</th><th scope="col">Situación</th><th scope="col">Ajuste</th></tr></thead>
              <tbody>
                @for (f of filas(); track f.id_usuario) {
                  <tr>
                    <th scope="row" class="nombre">{{ f.nombre }}</th>
                    <td class="num" data-etiqueta="Logro">{{ f.finalizo ? pct(f.porcentaje_logro) : '—' }}</td>
                    <td class="num nota" data-etiqueta="Nota">
                      <strong>{{ nota(f.nota) }}</strong>
                      @if (f.ajustada) { <span class="ayuda"> (calculada: {{ nota(f.nota_calculada) }})</span> }
                    </td>
                    <td data-etiqueta="Situación">
                      @if (f.nota === null) { <app-status-pill texto="No ingresó" tono="neutral" /> }
                      @else {
                        <app-status-pill [texto]="f.aprobado ? 'Aprobado' : 'Reprobado'" [tono]="f.aprobado ? 'success' : 'danger'" />
                        @if (f.ajustada) { <app-status-pill texto="Ajustada" tono="warning" /> }
                      }
                    </td>
                    <td data-etiqueta="Ajuste">
                      @if (f.nota === null) { <span class="ayuda">—</span> }
                      @else if (editando() === f.id_usuario) {
                        <div class="edicion">
                          <label>Nota<input class="field corto" type="number" min="1" max="7" step="0.1" [(ngModel)]="notaManual" [name]="'n' + f.id_usuario" /></label>
                          <label>Motivo<input class="field" type="text" maxlength="200" [(ngModel)]="motivo" [name]="'m' + f.id_usuario" placeholder="Por qué se ajusta" /></label>
                          <div class="acciones">
                            <button type="button" class="btn btn-primary" [disabled]="ocupado() || motivo.trim().length < 3" (click)="guardarAjuste(f)">Guardar</button>
                            <button type="button" class="btn btn-ghost" (click)="editando.set(null)">Cancelar</button>
                          </div>
                        </div>
                      } @else {
                        <div class="acciones">
                          <button type="button" class="btn btn-ghost" (click)="empezarAjuste(f)">Ajustar nota</button>
                          @if (f.ajustada) { <button type="button" class="btn btn-ghost" [disabled]="ocupado()" (click)="quitar(f)">Quitar ajuste</button> }
                        </div>
                        @if (f.motivo_ajuste) { <span class="ayuda">Motivo: {{ f.motivo_ajuste }}</span> }
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
      </app-card>
    }
  `,
  styles: `
    :host { display: grid; gap: var(--space-m); }
    .aviso { margin: 0; color: var(--color-ink-muted); font-size: var(--step--1); }
    .aviso-error { margin: 0; color: var(--color-danger-ink); }
    .atajos { display: flex; flex-wrap: wrap; gap: var(--space-2xs); margin-bottom: var(--space-s); }
    .campos { display: grid; grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)); gap: var(--space-s); }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    label.inline { display: flex; align-items: center; gap: var(--space-2xs); }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-2xs); align-items: center; margin-top: var(--space-s); }
    .ayuda { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .resumen { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: var(--space-s); }
    .dato { display: grid; gap: var(--space-3xs); padding: var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .dato .etq { color: var(--color-ink-muted); font-size: 0.8125rem; }
    .dato strong { font-size: var(--step-2); }
    .barras { display: grid; gap: var(--space-2xs); margin: 0; padding: 0; list-style: none; }
    .barras li { display: grid; grid-template-columns: 6rem 1fr 2.5rem; align-items: center; gap: var(--space-xs); }
    .pista { height: 0.875rem; border-radius: var(--radius-pill); background: var(--color-surface-muted); overflow: hidden; }
    .barra { display: block; height: 100%; min-width: 2px; background: var(--color-primary); border-radius: var(--radius-pill); }
    .descarga { display: flex; flex-wrap: wrap; gap: var(--space-s); align-items: center; margin-bottom: var(--space-s); }
    .tabla th, .tabla td { vertical-align: middle; }
    .tabla .acciones { margin-top: 0; }
    .tabla .btn-ghost { margin-left: calc(-1 * var(--space-xs)); }
    .tabla th.num-col, .tabla td.num { text-align: right; }
    .tabla td.num { font-variant-numeric: tabular-nums; }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: normal; color: var(--color-ink); }
    .nota strong { font-size: var(--step-1); line-height: 1.2; }
    .edicion { display: grid; gap: var(--space-2xs); }
    .corto { max-width: 7rem; }
  `,
})
export class CalificacionesResultadosComponent implements OnInit {
  private readonly store = inject(ActividadResultadosStore);
  private readonly api = inject(CalificacionesService);
  private readonly reportes = inject(ReportesService);

  protected readonly atajos = ATAJOS;
  protected readonly datos = signal<Calificaciones | null>(null);
  protected readonly error = signal(false);
  protected readonly falla = signal('');
  protected readonly ocupado = signal(false);
  protected readonly borrador = signal<EscalaNotas>({ ...ESCALA_POR_DEFECTO });
  protected readonly editando = signal<number | null>(null);
  protected notaManual = 4;
  protected motivo = '';
  protected conNumero = false;

  protected readonly r = computed(() => this.datos()!.resumen);
  protected readonly filas = computed(() => [...(this.datos()?.filas ?? [])].sort((a, b) => (a.nota === null ? 1 : 0) - (b.nota === null ? 1 : 0) || a.nombre.localeCompare(b.nombre, 'es')));
  protected readonly cambiada = computed(() => {
    const d = this.datos();
    return !!d && JSON.stringify(d.escala) !== JSON.stringify(this.borrador());
  });
  private readonly maximo = computed(() => Math.max(1, ...(this.datos()?.resumen.distribucion.map(d => d.cantidad) ?? [1])));

  ngOnInit(): void { this.cargar(); }

  protected cargar(): void {
    this.error.set(false);
    this.api.obtener(this.store.idSesion()).subscribe({
      next: d => this.recibir(d),
      error: () => this.error.set(true),
    });
  }

  private recibir(d: Calificaciones): void {
    this.datos.set(d);
    this.borrador.set({ ...d.escala });
    this.editando.set(null);
  }

  protected nota(v: number | null): string { return formatearNota(v, this.datos()?.escala.decimales ?? 1); }
  protected pct(v: number | null): string { return formatearPorcentaje(v); }
  protected ancho(n: number): number { return (n / this.maximo()) * 100; }

  protected poner<K extends keyof EscalaNotas>(campo: K, valor: EscalaNotas[K] | string | number): void {
    const v = typeof valor === 'string' ? Number(valor) : valor;
    this.borrador.update(b => ({ ...b, [campo]: v }));
  }

  protected descartar(): void { this.borrador.set({ ...this.datos()!.escala }); }

  private motivoError(err: unknown, por: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : por;
  }

  private ejecutar(llamada: ReturnType<CalificacionesService['obtener']>, por: string): void {
    this.falla.set('');
    this.ocupado.set(true);
    llamada.subscribe({
      next: d => { this.ocupado.set(false); this.recibir(d); },
      error: err => { this.ocupado.set(false); this.falla.set(this.motivoError(err, por)); },
    });
  }

  protected aplicar(): void {
    this.ejecutar(this.api.guardarEscala(this.store.idSesion(), this.borrador()), 'No se pudo guardar la escala.');
  }

  protected empezarAjuste(f: FilaCalificacion): void {
    this.notaManual = f.nota ?? this.datos()!.escala.nota_aprob;
    this.motivo = f.motivo_ajuste ?? '';
    this.editando.set(f.id_usuario);
  }

  protected guardarAjuste(f: FilaCalificacion): void {
    this.ejecutar(this.api.ajustar(this.store.idSesion(), f.id_usuario, Number(this.notaManual), this.motivo.trim()), 'No se pudo ajustar la nota.');
  }

  protected quitar(f: FilaCalificacion): void {
    this.ejecutar(this.api.quitarAjuste(this.store.idSesion(), f.id_usuario), 'No se pudo quitar el ajuste.');
  }

  protected descargar(formato: 'pdf' | 'xlsx'): void {
    this.falla.set('');
    this.ocupado.set(true);
    this.reportes.generar({ tipo: 'notas_actividad', formato, id_sesion: this.store.idSesion(), incluir_numero: this.conNumero,
      incluir_recomendaciones_ia: false, solo_recorrido_completo: false }).subscribe({
      next: a => { this.ocupado.set(false); this.reportes.guardar(a); },
      error: async (e: HttpErrorResponse) => { this.ocupado.set(false); this.falla.set(await this.reportes.mensajeDeError(e)); },
    });
  }
}
