import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { CategoriaInteresAdmin, CursoAdmin, DetalleGustoAdmin, PerfilInteresAdmin, ResultadoPlantillaIntereses, UsuarioAdmin } from '../../../core/models/admin.model';
import { AdminService } from '../../../core/services/admin.service';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';

/** Lo que pregunta el cuestionario en cada categoría, después del gusto principal. */
const PREGUNTAS: Record<string, { favorito: string; preferencia: string }> = {
  'Deportes': { favorito: 'Equipo o deportista favorito', preferencia: 'Lo que más le gusta de ese deporte' },
  'Música': { favorito: 'Cantante o grupo favorito', preferencia: 'Canción o álbum favorito' },
  'Videojuegos': { favorito: 'Personaje, equipo o elemento favorito', preferencia: 'Lo que más le gusta hacer en ese videojuego' },
  'Cine y Series': { favorito: 'Personaje favorito', preferencia: 'Tipo de películas o series que más le gustan' },
  'Manga y Anime': { favorito: 'Personaje favorito', preferencia: 'Lo que más le gusta de ese anime o manga' },
};

/** Intereses: plantilla CSV para cargar a varios estudiantes, perfil de cada uno y catálogo de gustos (las 5 categorías son fijas). */
@Component({
  selector: 'app-admin-intereses',
  imports: [FormsModule, PageHeaderComponent, SkeletonComponent, ErrorStateComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header titulo="Intereses" subtitulo="Lo que le gusta a cada estudiante. La IA lo usa (sin nombres) para personalizar las preguntas del grupo G3." />
      @if (mensaje()) { <p class="mensaje" role="status">{{ mensaje() }}</p> }
      @if (falla()) { <p class="aviso-error" role="alert">{{ falla() }}</p> }

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar los intereses." (reintentar)="cargar()" />
      } @else if (catalogo() === null) {
        <app-skeleton variante="row" [cantidad]="5" />
      } @else {
        <section class="bloque" aria-labelledby="plantilla">
          <h2 id="plantilla">Cargar con una plantilla</h2>
          <ol class="pasos">
            <li>Descarga la plantilla. Si eliges un curso, viene con sus estudiantes.</li>
            <li>Llénala con los nombres, <strong>sin artículos ni pronombres</strong>. En cada categoría: el gusto principal, el favorito y lo que más le gusta. Ejemplo en Videojuegos: <em>Fortnite · Buggy · jugar en equipo</em>.</li>
            <li>Súbela aquí, revisa lo que va a pasar y confirma.</li>
          </ol>
          <div class="fila">
            <label>Curso (opcional)
              <select class="field" [ngModel]="cursoPlantilla" (ngModelChange)="cursoPlantilla = $event" name="cursoPlantilla">
                <option [ngValue]="null">Plantilla en blanco</option>
                @for (c of cursos(); track c.id_curso_anio) { <option [ngValue]="c.id_curso_anio">{{ c.nombre }} {{ c.anio }}</option> }
              </select>
            </label>
            <button type="button" class="btn btn-secondary" (click)="descargar()">Descargar plantilla</button>
          </div>
          <div class="fila">
            <label>Archivo llenado (.csv)
              <input class="field" type="file" accept=".csv,text/csv" (change)="leerArchivo($event)" />
            </label>
          </div>
          <label>O pega aquí el contenido
            <textarea class="field" rows="4" [ngModel]="textoImportar()" (ngModelChange)="cambiarTexto($event)" name="imp" placeholder="Número de estudiante;Nombre;…"></textarea>
          </label>
          <div class="acciones">
            <button type="button" class="btn btn-secondary" [disabled]="!textoImportar().trim() || trabajando()" (click)="revisar()">Revisar</button>
            <button type="button" class="btn btn-primary" [disabled]="!puedeImportar() || trabajando()" (click)="importar()">Importar</button>
          </div>

          @if (vista(); as v) {
            <div class="resumen" role="status">
              <strong>{{ v.aplicado ? 'Importado' : 'Vista previa' }}:</strong>
              {{ v.resumen.estudiantes }} {{ v.resumen.estudiantes === 1 ? 'estudiante' : 'estudiantes' }} sin problemas
              · {{ v.resumen.gustos_nuevos }} {{ v.resumen.gustos_nuevos === 1 ? 'gusto nuevo' : 'gustos nuevos' }}
              @if (v.resumen.con_aviso) { · {{ v.resumen.con_aviso }} con aviso }
              @if (v.resumen.con_error) { · {{ v.resumen.con_error }} con error (no se importan) }
            </div>
            <ul class="filas">
              @for (f of v.filas; track f.linea) {
                <li [class.con-error]="f.errores.length">
                  <strong>Línea {{ f.linea }} · {{ f.estudiante ?? f.numero }}</strong>
                  @for (e of f.errores; track e) { <p class="aviso-error">{{ e }}</p> }
                  @for (c of f.cambios; track c.categoria) {
                    <p class="cambio">
                      {{ c.categoria }}: <strong>{{ c.gusto }}</strong>
                      @if (c.gusto_nuevo) { <span class="etiqueta">nuevo</span> }
                      @if (c.favorito) { · favorito: {{ c.favorito }} }
                      @if (c.preferencia) { · le gusta: {{ c.preferencia }} }
                      @if (c.parecido_a) { <span class="aviso">Se parece a «{{ c.parecido_a }}», que ya existe. Si es el mismo, corrige el nombre en el archivo antes de importar.</span> }
                    </p>
                  }
                </li>
              }
            </ul>
          }
        </section>

        <section class="bloque" aria-labelledby="perfil">
          <h2 id="perfil">Intereses de un estudiante</h2>
          <div class="fila">
            <input class="field" type="search" [ngModel]="busqueda" (ngModelChange)="buscar($event)" name="busq" placeholder="Buscar por nombre o número" aria-label="Buscar estudiante" />
          </div>
          @if (resultados().length) {
            <div class="chips">
              @for (u of resultados(); track u.id_usuario) { <button type="button" class="btn btn-ghost btn-sm" (click)="elegir(u)">{{ u.nombre_usuario }} ({{ u.numero_estudiante }})</button> }
            </div>
          }
          @if (elegido(); as u) {
            <h3>{{ u.nombre_usuario }}</h3>
            @for (c of catalogo(); track c.id_categoria) {
              <fieldset>
                <legend>{{ c.nombre }}</legend>
                <div class="gustos">
                  @for (g of c.detalles; track g.id_detalle) {
                    <label class="gusto"><input type="checkbox" [checked]="tiene(c.id_categoria, g.id_detalle)" (change)="alternar(c.id_categoria, g.id_detalle)" /> {{ g.nombre_detalle }}</label>
                  } @empty { <span class="ayuda">Sin gustos en esta categoría.</span> }
                </div>
                @for (g of c.detalles; track g.id_detalle) {
                  @if (tiene(c.id_categoria, g.id_detalle)) {
                    <div class="detalles">
                      <strong class="detalles-titulo">{{ g.nombre_detalle }}</strong>
                      <label>{{ pregunta(c.nombre, 'favorito') }}
                        <input class="field" maxlength="150" [ngModel]="detalle(c.id_categoria, g.id_detalle).favorito" (ngModelChange)="poner(c.id_categoria, g.id_detalle, 'favorito', $event)" [name]="'fav' + g.id_detalle" />
                      </label>
                      <label>{{ pregunta(c.nombre, 'preferencia') }}
                        <input class="field" maxlength="200" [ngModel]="detalle(c.id_categoria, g.id_detalle).preferencia" (ngModelChange)="poner(c.id_categoria, g.id_detalle, 'preferencia', $event)" [name]="'pref' + g.id_detalle" />
                      </label>
                    </div>
                  }
                }
              </fieldset>
            }
            <div class="acciones"><button type="button" class="btn btn-primary" (click)="guardarPerfil()">Guardar intereses</button></div>
          }
        </section>

        <section class="bloque" aria-labelledby="cat">
          <h2 id="cat">Catálogo de gustos</h2>
          <p class="ayuda">Las 5 categorías son fijas. Los gustos nuevos se crean solos al importar la plantilla; aquí puedes agregarlos o borrar los que nadie usa.</p>
          @for (c of catalogo(); track c.id_categoria) {
            <details>
              <summary>{{ c.nombre }} <span class="ayuda">· {{ c.detalles.length }} gustos · {{ c.n_perfiles }} estudiantes</span></summary>
              <ul class="lista">
                @for (g of c.detalles; track g.id_detalle) {
                  <li>{{ g.nombre_detalle }} <button type="button" class="btn btn-ghost btn-sm" [disabled]="g.en_uso" (click)="borrarGusto(g.id_detalle)" [attr.aria-label]="'Borrar ' + g.nombre_detalle">Borrar</button></li>
                }
              </ul>
              <div class="fila">
                <input class="field" [(ngModel)]="gustoNuevo[c.id_categoria]" [name]="'g' + c.id_categoria" placeholder="Gusto nuevo" [attr.aria-label]="'Gusto nuevo en ' + c.nombre" />
                <button type="button" class="btn btn-secondary btn-sm" [disabled]="!(gustoNuevo[c.id_categoria] ?? '').trim()" (click)="agregarGusto(c.id_categoria)">Agregar gusto</button>
              </div>
            </details>
          }
        </section>
      }
    </div>
  `,
  styles: `
    .bloque { display: grid; gap: var(--space-s); margin-bottom: var(--space-m); padding: var(--space-m); border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
    .bloque h2 { margin: 0; font-size: var(--step-1); }
    h3 { margin: 0; font-size: var(--step-0); }
    label { display: grid; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 500; }
    .pasos { margin: 0; padding-left: var(--space-m); display: grid; gap: var(--space-3xs); font-size: 0.9rem; }
    fieldset { margin: 0; padding: var(--space-xs) var(--space-s); border: 1px solid var(--color-border); border-radius: var(--radius-card); }
    legend { padding: 0 var(--space-3xs); font-weight: 600; }
    .gustos { display: flex; flex-wrap: wrap; gap: var(--space-2xs) var(--space-s); }
    .detalles { display: grid; gap: var(--space-2xs); margin-top: var(--space-xs); padding: var(--space-xs); border-left: 3px solid var(--color-border); }
    .detalles-titulo { font-size: 0.875rem; }
    .gusto { display: flex; align-items: center; gap: var(--space-3xs); font-size: 0.875rem; font-weight: 400; }
    .fila, .acciones, .chips { display: flex; flex-wrap: wrap; gap: var(--space-2xs); align-items: end; }
    .resumen { padding: var(--space-xs) var(--space-s); border-radius: var(--radius-card); background: var(--color-surface-sunken, var(--color-surface)); border: 1px solid var(--color-border); }
    .filas { margin: 0; padding: 0; list-style: none; display: grid; gap: var(--space-2xs); max-height: 28rem; overflow: auto; }
    .filas li { padding: var(--space-2xs) var(--space-xs); border: 1px solid var(--color-border); border-radius: var(--radius-card); }
    .filas li.con-error { border-color: var(--color-danger-ink); }
    .cambio { margin: var(--space-3xs) 0 0; font-size: 0.875rem; }
    .etiqueta { margin-left: var(--space-3xs); padding: 0 var(--space-2xs); border-radius: 999px; background: var(--color-border); font-size: 0.75rem; }
    .aviso { display: block; color: var(--color-warning-ink, var(--color-ink-muted)); font-size: var(--step--1); }
    .lista { margin: var(--space-2xs) 0; padding-left: var(--space-m); display: grid; gap: var(--space-3xs); }
    details { padding: var(--space-2xs) 0; border-bottom: 1px solid var(--color-border); }
    summary { cursor: pointer; font-weight: 600; }
    .ayuda { margin: 0; color: var(--color-ink-muted); font-size: var(--step--1); font-weight: 400; }
    .mensaje { margin: 0; color: var(--color-success-ink); }
    .aviso-error { margin: 0; color: var(--color-danger-ink); }
  `,
})
export class AdminInteresesComponent {
  private readonly api = inject(AdminService);

  protected readonly catalogo = signal<CategoriaInteresAdmin[] | null>(null);
  protected readonly cursos = signal<CursoAdmin[]>([]);
  protected readonly error = signal(false);
  protected readonly mensaje = signal('');
  protected readonly falla = signal('');
  protected readonly resultados = signal<UsuarioAdmin[]>([]);
  protected readonly elegido = signal<UsuarioAdmin | null>(null);
  protected readonly vista = signal<ResultadoPlantillaIntereses | null>(null);
  protected readonly trabajando = signal(false);
  protected readonly textoImportar = signal('');
  /** La vista previa corresponde al texto actual y tiene al menos una fila sin errores. */
  protected readonly puedeImportar = signal(false);

  protected busqueda = '';
  protected perfil: PerfilInteresAdmin[] = [];
  protected cursoPlantilla: number | null = null;
  protected gustoNuevo: Partial<Record<number, string>> = {};

  constructor() {
    this.cargar();
    this.api.cursos().subscribe({ next: c => this.cursos.set(c), error: () => undefined });
  }

  protected cargar(): void {
    this.error.set(false);
    this.api.intereses().subscribe({ next: c => this.catalogo.set(c), error: () => this.error.set(true) });
  }

  private motivo(err: unknown, por: string): string {
    const d = err instanceof HttpErrorResponse ? err.error?.detail : null;
    return typeof d === 'string' ? d : por;
  }
  private ok(t: string): void { this.mensaje.set(t); this.falla.set(''); }
  private mal(err: unknown, por: string): void { this.mensaje.set(''); this.falla.set(this.motivo(err, por)); }

  // ---- plantilla CSV
  protected descargar(): void {
    this.api.plantillaIntereses(this.cursoPlantilla).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'plantilla-intereses.csv';
        a.click();
        URL.revokeObjectURL(url);
        this.ok('Plantilla descargada. Ábrela con Excel, llénala y vuelve a subirla.');
      },
      error: e => this.mal(e, 'No se pudo descargar la plantilla.'),
    });
  }

  protected async leerArchivo(ev: Event): Promise<void> {
    const archivo = (ev.target as HTMLInputElement).files?.[0];
    if (!archivo) return;
    const bytes = await archivo.arrayBuffer();
    let texto: string;
    try { texto = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
    catch { texto = new TextDecoder('windows-1252').decode(bytes); } // Excel a veces guarda así: se conservan las tildes
    this.cambiarTexto(texto);
  }

  protected cambiarTexto(texto: string): void {
    this.textoImportar.set(texto);
    this.vista.set(null);
    this.puedeImportar.set(false);
  }

  protected revisar(): void {
    this.trabajando.set(true);
    this.api.importarPlantillaIntereses(this.textoImportar(), false).subscribe({
      next: r => { this.vista.set(r); this.puedeImportar.set(r.resumen.estudiantes > 0); this.trabajando.set(false); this.falla.set(''); this.mensaje.set(''); },
      error: e => { this.trabajando.set(false); this.puedeImportar.set(false); this.mal(e, 'No se pudo revisar el archivo.'); },
    });
  }

  protected importar(): void {
    this.trabajando.set(true);
    this.api.importarPlantillaIntereses(this.textoImportar(), true).subscribe({
      next: r => { this.vista.set(r); this.puedeImportar.set(false); this.trabajando.set(false); this.ok('Intereses importados.'); this.cargar(); },
      error: e => { this.trabajando.set(false); this.mal(e, 'No se pudo importar.'); },
    });
  }

  // ---- perfil de un estudiante
  protected buscar(q: string): void {
    this.busqueda = q;
    if (q.trim().length < 2) { this.resultados.set([]); return; }
    this.api.usuarios({ q: q.trim(), rol: 'Alumno', activo: true }).subscribe({ next: u => this.resultados.set(u.slice(0, 8)), error: () => undefined });
  }

  protected elegir(u: UsuarioAdmin): void {
    this.elegido.set(u);
    this.resultados.set([]);
    this.api.perfilUsuario(u.id_usuario).subscribe({ next: p => this.perfil = this.copiar(p), error: e => this.mal(e, 'No se pudo cargar el perfil.') });
  }

  protected pregunta(categoria: string, campo: 'favorito' | 'preferencia'): string {
    return PREGUNTAS[categoria]?.[campo] ?? (campo === 'favorito' ? 'Favorito dentro de este gusto' : 'Lo que más le gusta');
  }

  protected tiene(idCat: number, idDet: number): boolean {
    return this.perfil.find(p => p.id_categoria === idCat)?.ids_detalle.includes(idDet) ?? false;
  }

  protected alternar(idCat: number, idDet: number): void {
    let p = this.perfil.find(x => x.id_categoria === idCat);
    if (!p) { p = { id_categoria: idCat, ids_detalle: [] }; this.perfil = [...this.perfil, p]; }
    const estaba = p.ids_detalle.includes(idDet);
    p.ids_detalle = estaba ? p.ids_detalle.filter(i => i !== idDet) : [...p.ids_detalle, idDet];
    if (estaba) p.detalles = (p.detalles ?? []).filter(d => d.id_detalle !== idDet);
  }

  private copiar(perfil: PerfilInteresAdmin[]): PerfilInteresAdmin[] {
    return perfil.map(x => ({ id_categoria: x.id_categoria, ids_detalle: [...x.ids_detalle], detalles: (x.detalles ?? []).map(d => ({ ...d })) }));
  }

  /** Favorito y preferencia de un gusto elegido (vacíos si aún no los tiene). */
  protected detalle(idCat: number, idDet: number): DetalleGustoAdmin {
    return this.perfil.find(p => p.id_categoria === idCat)?.detalles?.find(d => d.id_detalle === idDet) ?? { id_detalle: idDet, favorito: null, preferencia: null };
  }

  protected poner(idCat: number, idDet: number, campo: 'favorito' | 'preferencia', valor: string): void {
    const p = this.perfil.find(x => x.id_categoria === idCat);
    if (!p) return;
    p.detalles = p.detalles ?? [];
    let d = p.detalles.find(x => x.id_detalle === idDet);
    if (!d) { d = { id_detalle: idDet, favorito: null, preferencia: null }; p.detalles.push(d); }
    d[campo] = valor;
  }

  protected guardarPerfil(): void {
    const u = this.elegido();
    if (!u) return;
    this.api.guardarPerfil(u.id_usuario, this.perfil.filter(p => p.ids_detalle.length)).subscribe({
      next: p => { this.perfil = this.copiar(p); this.ok('Intereses guardados.'); this.cargar(); },
      error: e => this.mal(e, 'No se pudieron guardar los intereses.'),
    });
  }

  // ---- catálogo de gustos
  protected agregarGusto(idCat: number): void {
    this.api.crearGusto(idCat, (this.gustoNuevo[idCat] ?? '').trim()).subscribe({ next: c => { this.catalogo.set(c); this.gustoNuevo[idCat] = ''; this.ok('Gusto agregado.'); }, error: e => this.mal(e, 'No se pudo agregar el gusto.') });
  }

  protected borrarGusto(id: number): void {
    this.api.eliminarGusto(id).subscribe({ next: c => { this.catalogo.set(c); this.ok('Gusto borrado.'); }, error: e => this.mal(e, 'No se pudo borrar el gusto.') });
  }
}
