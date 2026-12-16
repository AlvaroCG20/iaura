import { ChangeDetectionStrategy, Component, computed, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { AnalisisMotivacion, CursoAdmin, DescriptivoFactor, InstrumentoMotivacion, SalaFilaAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { MotivacionCargaComponent, OpcionCarga } from './motivacion-carga';

/** Número con coma decimal (formato chileno). */
export function fmt(v: number | null | undefined, dec = 2): string {
  return v === null || v === undefined ? '—' : v.toLocaleString('es-CL', { minimumFractionDigits: dec, maximumFractionDigits: dec });
}
export function fmtP(p: number | null | undefined): string {
  return p === null || p === undefined ? '—' : p < 0.001 ? '< 0,001' : fmt(p, 3);
}

/** Cuestionarios de motivación: cargar respuestas (MMQ y KIM) y ver el análisis Papel vs Juego. Solo administradores. */
@Component({
  selector: 'app-admin-motivacion',
  imports: [FormsModule, PageHeaderComponent, SkeletonComponent, MotivacionCargaComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Motivación" subtitulo="Cuestionarios de motivación: carga de respuestas y análisis Papel vs Juego. Solo para administración." />

      <div class="pestanas" role="tablist">
        <button type="button" role="tab" [attr.aria-selected]="pestana() === 'cargar'" [class.activa]="pestana() === 'cargar'" (click)="pestana.set('cargar')">Cargar respuestas</button>
        <button type="button" role="tab" [attr.aria-selected]="pestana() === 'resultados'" [class.activa]="pestana() === 'resultados'" (click)="pestana.set('resultados')">Resultados</button>
      </div>

      @if (errorCarga()) { <p class="aviso-error" role="alert">{{ errorCarga() }}</p> }

      @if (pestana() === 'cargar') {
        <app-motivacion-carga instrumento="MMQ" titulo="Motivación hacia la matemática (MMQ) · al inicio"
          ayuda="19 afirmaciones en 5 secciones (A a E), del 1 al 5. Se carga por curso. La plantilla trae a los estudiantes y una columna por afirmación (A1, A2… E4). Celda vacía = sin responder."
          etiqueta="Curso" [opciones]="opcionesCursos()" />
        <app-motivacion-carga instrumento="KIM" titulo="Motivación situacional (KIM) · después de la actividad"
          ayuda="12 afirmaciones en 4 secciones (A a D), del 1 al 5. Se carga por sala: de ella sale el grupo (Papel o Juego)."
          etiqueta="Sala de la actividad" [opciones]="opcionesSalas()" />
      } @else {
        <section class="bloque">
          <h2>¿Qué salas comparar?</h2>
          <p class="ayuda">Marca las salas de la prueba en papel y las del juego (G1, G2 y G3 cuentan juntas como «Juego»).</p>
          <div class="dos">
            <fieldset><legend>Papel</legend>
              @for (s of salas(); track s.id_sesion) {
                <label class="inline"><input type="checkbox" [checked]="papel().includes(s.id_sesion)" (change)="marcar(papel, s.id_sesion)" /> {{ etiquetaSala(s) }}</label>
              } @empty { <span class="ayuda">No hay salas.</span> }
            </fieldset>
            <fieldset><legend>Juego</legend>
              @for (s of salas(); track s.id_sesion) {
                <label class="inline"><input type="checkbox" [checked]="juego().includes(s.id_sesion)" (change)="marcar(juego, s.id_sesion)" /> {{ etiquetaSala(s) }}</label>
              } @empty { <span class="ayuda">No hay salas.</span> }
            </fieldset>
          </div>
          <div class="acciones">
            <button type="button" class="btn btn-primary" [disabled]="!papel().length || !juego().length || cargando()" (click)="calcular()">Calcular análisis</button>
            <button type="button" class="btn btn-secondary" [disabled]="!papel().length || !juego().length" (click)="descargar()">Descargar Excel</button>
            <label class="inline"><input type="checkbox" [(ngModel)]="conNumero" name="conNumero" /> Incluir número de estudiante (por defecto solo un código)</label>
          </div>
          @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }
        </section>

        @if (cargando()) { <app-skeleton variante="row" [cantidad]="4" /> }
        @if (a(); as an) {
          <section class="bloque notas" aria-label="Cómo leer los resultados">
            <h2>Antes de leer</h2>
            <ul>@for (n of an.notas; track n) { <li>{{ n }}</li> }</ul>
          </section>

          <section class="bloque">
            <h2>Datos disponibles</h2>
            <div class="tabla-marco"><table class="tabla">
              <caption class="sr-only">Personas con datos por grupo</caption>
              <thead><tr><th scope="col">Grupo</th><th scope="col">Con KIM</th><th scope="col">Con MMQ</th><th scope="col">Con ambos</th></tr></thead>
              <tbody>
                @for (g of grupos; track g) {
                  <tr><th scope="row">{{ g }}</th><td class="num">{{ an.calidad.grupos[g].con_kim }}</td><td class="num">{{ an.calidad.grupos[g].con_mmq }}</td><td class="num">{{ an.calidad.grupos[g].con_ambos }}</td></tr>
                }
              </tbody>
            </table></div>
            @if (an.calidad.sin_grupo) { <p class="ayuda">{{ an.calidad.sin_grupo }} personas con MMQ no tienen KIM ni participación en las salas elegidas: no entran en las comparaciones.</p> }
          </section>

          @for (instr of instrumentos; track instr) {
            <section class="bloque">
              <h2>{{ an.instrumentos[instr] }}</h2>
              <h3>Confiabilidad (¿las preguntas de cada factor miden lo mismo? Alfa de Cronbach)</h3>
              <div class="tabla-marco"><table class="tabla">
                <caption class="sr-only">Confiabilidad por factor</caption>
                <thead><tr><th scope="col">Factor</th><th scope="col">Ítems</th><th scope="col">n</th><th scope="col">Alfa de Cronbach</th><th scope="col">Lectura</th></tr></thead>
                <tbody>
                  @for (f of an.fiabilidad[instr]; track f.clave) {
                    <tr><th scope="row">{{ f.factor }}</th><td class="num">{{ f.k }}</td><td class="num">{{ f.n }}</td>
                      <td class="num">{{ fmt(f.alfa) }}</td><td>{{ f.calificacion }}</td></tr>
                  }
                </tbody>
              </table></div>

              <h3>Promedios por grupo (1 a 5)</h3>
              <div class="tabla-marco"><table class="tabla">
                <caption class="sr-only">Descriptivos por grupo</caption>
                <thead><tr><th scope="col">Factor</th><th scope="col">Grupo</th><th scope="col">n</th><th scope="col">Media</th><th scope="col">DE</th><th scope="col">Mediana</th><th scope="col">% con 4 o 5</th></tr></thead>
                <tbody>
                  @for (d of descriptivos(instr); track d.clave + d.grupo) {
                    <tr><th scope="row">{{ d.factor }}</th><td>{{ d.grupo }}</td><td class="num">{{ d.n }}</td><td class="num">{{ fmt(d.media) }}</td><td class="num">{{ fmt(d.de) }}</td><td class="num">{{ fmt(d.mediana, 1) }}</td><td class="num">{{ fmt(d.pct_4_5, 0) }}</td></tr>
                  }
                </tbody>
              </table></div>

              <h3>{{ instr === 'MMQ' ? 'Punto de partida: ¿los cursos eran parecidos antes de la actividad?' : 'Experiencia en la actividad: Papel vs Juego' }}</h3>
              <div class="tabla-marco"><table class="tabla">
                <caption class="sr-only">Comparación entre grupos</caption>
                <thead><tr><th scope="col">Factor</th><th scope="col">Papel</th><th scope="col">Juego</th><th scope="col">Diferencia (Papel − Juego)</th><th scope="col">t (gl)</th><th scope="col">p</th><th scope="col">d de Cohen</th><th scope="col">Lectura</th></tr></thead>
                <tbody>
                  @for (c of an.comparaciones[instr]; track c.clave) {
                    <tr><th scope="row">{{ c.factor }}</th><td class="num">{{ fmt(c.media_a) }}</td><td class="num">{{ fmt(c.media_b) }}</td>
                      <td class="num">{{ fmt(c.diferencia) }}</td>
                      <td class="num">@if (c.t !== null) { {{ fmt(c.t) }} ({{ c.gl }}) } @else { — }</td>
                      <td class="num">{{ fmtP(c.p) }}</td><td class="num">{{ fmt(c.d) }}</td>
                      <td class="lectura">{{ c.interpretacion }}</td></tr>
                  }
                </tbody>
              </table></div>
            </section>
          }

        }
      }
    </div>
  `,
  styles: `
    .page { display: grid; gap: var(--space-m); }
    .pestanas { display: flex; gap: var(--space-2xs); border-bottom: 1px solid var(--color-border); }
    .pestanas button { padding: var(--space-xs) var(--space-s); background: none; border: 0; border-bottom: 3px solid transparent; font: inherit; font-weight: 600; color: var(--color-ink-muted); cursor: pointer; }
    .pestanas button.activa { color: var(--color-primary-ink); border-bottom-color: var(--color-primary); }
    .bloque { display: grid; gap: var(--space-s); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .bloque h2 { margin: 0; font-size: var(--step-1); }
    .bloque h3 { margin: var(--space-xs) 0 0; font-size: var(--step-0); }
    .dos { display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: var(--space-s); }
    fieldset { display: grid; gap: var(--space-2xs); border: 1px solid var(--color-border); border-radius: var(--radius-card); padding: var(--space-s); }
    label.inline { display: flex; gap: var(--space-2xs); align-items: center; font-size: 0.9375rem; }
    .acciones { display: flex; flex-wrap: wrap; gap: var(--space-s); align-items: center; }
    .ayuda { margin: 0; color: var(--color-ink-muted); font-size: var(--step--1); }
    .aviso-error { margin: 0; color: var(--color-danger-ink); }
    .notas ul { margin: 0; padding-left: var(--space-m); color: var(--color-ink-muted); display: grid; gap: var(--space-3xs); }
    .lectura { min-width: 16rem; font-size: 0.875rem; white-space: normal; }
  `,
})
export class AdminMotivacionComponent implements OnInit {
  private readonly api = inject(AdminService);

  protected readonly fmt = fmt;
  protected readonly fmtP = fmtP;
  protected readonly grupos = ['Papel', 'Juego'] as const;
  protected readonly instrumentos: InstrumentoMotivacion[] = ['MMQ', 'KIM'];

  protected readonly pestana = signal<'cargar' | 'resultados'>('cargar');
  protected readonly cursos = signal<CursoAdmin[]>([]);
  protected readonly salas = signal<SalaFilaAdmin[]>([]);
  protected readonly errorCarga = signal('');
  protected readonly papel = signal<number[]>([]);
  protected readonly juego = signal<number[]>([]);
  protected readonly a = signal<AnalisisMotivacion | null>(null);
  protected readonly cargando = signal(false);
  protected readonly falla = signal('');
  protected conNumero = false;

  protected readonly opcionesCursos = computed<OpcionCarga[]>(() => this.cursos().map(c => ({ id: c.id_curso_anio, texto: `${c.nombre} ${c.anio}` })));
  protected readonly opcionesSalas = computed<OpcionCarga[]>(() => this.salas().map(s => ({ id: s.id_sesion, texto: this.etiquetaSala(s) })));

  ngOnInit(): void {
    this.api.cursos().subscribe({ next: c => this.cursos.set(c), error: () => this.errorCarga.set('No pudimos cargar los cursos.') });
    this.api.salas().subscribe({
      next: s => {
        this.salas.set(s);
        this.papel.set(s.filter(x => (x.grupo_exp ?? '').toUpperCase() === 'PAPEL').map(x => x.id_sesion));
        this.juego.set(s.filter(x => ['G1', 'G2', 'G3'].includes((x.grupo_exp ?? '').toUpperCase())).map(x => x.id_sesion));
      },
      error: () => this.errorCarga.set('No pudimos cargar las salas.'),
    });
  }

  protected etiquetaSala(s: SalaFilaAdmin): string {
    return `${s.codigo} · ${s.actividad ?? 'sin actividad'} · ${s.curso ?? ''} · ${s.grupo_exp ?? 'sin grupo'}`;
  }

  protected marcar(lista: ReturnType<typeof signal<number[]>>, id: number): void {
    lista.update(l => (l.includes(id) ? l.filter(x => x !== id) : [...l, id]));
  }

  protected descriptivos(instr: InstrumentoMotivacion): DescriptivoFactor[] {
    return this.a()?.descriptivos.filter(d => d.instrumento === instr) ?? [];
  }

  private motivo(err: unknown, por: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : por;
  }

  protected calcular(): void {
    this.falla.set('');
    this.cargando.set(true);
    this.api.resultadosMotivacion(this.papel(), this.juego()).subscribe({
      next: r => { this.cargando.set(false); this.a.set(r); },
      error: err => { this.cargando.set(false); this.falla.set(this.motivo(err, 'No se pudo calcular el análisis.')); },
    });
  }

  protected descargar(): void {
    this.falla.set('');
    this.api.exportarMotivacion(this.papel(), this.juego(), this.conNumero).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const el = document.createElement('a');
        el.href = url;
        el.download = 'motivacion-papel-vs-juego.xlsx';
        el.click();
        URL.revokeObjectURL(url);
      },
      error: err => this.falla.set(this.motivo(err, 'No se pudo descargar el Excel.')),
    });
  }
}
