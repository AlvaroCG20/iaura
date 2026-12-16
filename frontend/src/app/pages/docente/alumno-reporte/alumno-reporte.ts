import { ChangeDetectionStrategy, Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ClasificacionTransicion, ResumenInteraccionEstudiante } from '../../../core/models/exploracion.model';
import { AnaliticaEstudiante, DesempenoCursoPreguntaItem, EvidenciaInteraccionPregunta } from '../../../core/models/analitica.model';
import { AnaliticaService } from '../../../core/services/analitica.service';
import { formatearDuracion } from '../../../core/utils/duracion';
import { BarItem, BarListComponent } from '../../../shared/charts/bar-list/bar-list';
import { formatearPorcentaje, textoAciertos, tonoPorLogro } from '../../../shared/charts/logro';
import { InteractionEvidenceComponent } from '../../../shared/components/interaction-evidence/interaction-evidence';
import { MathTextComponent } from '../../../shared/components/math-text/math-text';
import { RevisionListaComponent } from '../../../shared/components/revision-lista/revision-lista';
import { CardComponent } from '../../../shared/ui/card/card';
import { ErrorStateComponent } from '../../../shared/ui/error-state/error-state';
import { PageHeaderComponent } from '../../../shared/ui/page-header/page-header';
import { SkeletonComponent } from '../../../shared/ui/skeleton/skeleton';
import { StatTileComponent } from '../../../shared/ui/stat-tile/stat-tile';
import { StatusPillComponent } from '../../../shared/ui/status-pill/status-pill';
import { BuenasPracticasComponent } from '../../../shared/recomendaciones/buenas-practicas';
import { RefuerzoDocenteComponent } from '../../../shared/refuerzo/refuerzo-docente';
import { RecomendacionesIaComponent } from '../../../shared/recomendaciones/recomendaciones-ia';
import { TabsComponent } from '../../../shared/ui/tabs/tabs';

const CAMBIO: Record<ClasificacionTransicion, string> = {
  sin_cambio: 'Primera y última selección iguales',
  incorrecta_a_correcta: 'De incorrecta a correcta',
  correcta_a_incorrecta: 'De correcta a incorrecta',
  incorrecta_a_incorrecta: 'Entre selecciones incorrectas',
  indeterminada: 'No se puede determinar',
};

type Evidencia = { estado: 'cargando' | 'error' | 'listo'; datos: EvidenciaInteraccionPregunta | null };

/** Informe individual para el docente: resumen, revisión de respuestas y registro de interacción. */
@Component({
  selector: 'app-docente-alumno-reporte',
  imports: [RouterLink, PageHeaderComponent, CardComponent, StatTileComponent, BarListComponent, TabsComponent, RevisionListaComponent,
    InteractionEvidenceComponent, MathTextComponent, StatusPillComponent, SkeletonComponent, ErrorStateComponent,
    BuenasPracticasComponent, RecomendacionesIaComponent, RefuerzoDocenteComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page">
      <app-page-header [titulo]="datos()?.nombre_estudiante ?? 'Informe del estudiante'"
        [subtitulo]="datos() ? 'N.º ' + datos()!.numero_estudiante + ' · ' + datos()!.nombre_actividad : ''"
        [migajas]="[{ label: 'Actividades', link: '/docente/actividades' },
                    { label: datos()?.nombre_actividad ?? 'Actividad', link: ['/docente/sesiones', idSesion, 'estudiantes'] },
                    { label: datos()?.nombre_estudiante ?? 'Estudiante' }]">
        @if (datos()) {
          <a acciones class="btn btn-secondary" routerLink="/docente/reportes"
            [queryParams]="{ tipo: 'informe_estudiante', sesion: idSesion, usuario: idUsuario }">Descargar informe</a>
        }
      </app-page-header>

      @if (error()) {
        <app-error-state mensaje="No pudimos cargar el informe de este estudiante." (reintentar)="cargar()" />
      } @else if (datos(); as d) {
        @if (!d.finalizo) {
          <p class="aviso" role="status"><strong>No completó la actividad.</strong> Lo que ves es lo registrado hasta ese momento; no conviene interpretarlo como su nivel de logro.</p>
        }

        <app-tabs etiqueta="Secciones del informe" idPrefix="informe" [items]="d.es_papel ? pestanasPapel : pestanas" [(activa)]="pestana" />

        @switch (pestana()) {
          @case ('resumen') {
            <div id="informe-panel-resumen" role="tabpanel" aria-labelledby="informe-resumen" tabindex="0" class="panel">
              <div class="indicadores">
                <app-stat-tile etiqueta="Preguntas correctas" icono="circle-check" tono="success" [valor]="d.total_correctas" [detalle]="'de ' + d.total_preguntas + ' preguntas'" />
                <app-stat-tile etiqueta="Preguntas incorrectas" icono="circle-alert" tono="danger" [valor]="d.total_incorrectas" [detalle]="'de ' + d.total_preguntas + ' preguntas'" />
                <app-stat-tile etiqueta="Sin responder" icono="clock" tono="warning" [valor]="d.total_descubiertas_sin_responder + d.total_no_encontradas"
                  [detalle]="d.es_papel ? d.total_descubiertas_sin_responder + ' en blanco' : d.total_descubiertas_sin_responder + ' vistas sin responder · ' + d.total_no_encontradas + ' no encontradas'" />
                <app-stat-tile etiqueta="Porcentaje de logro" icono="target" [tono]="tono(d.porcentaje_logro)" [valor]="fmt(d.porcentaje_logro)"
                  [detalle]="d.comparacion_curso.promedio_curso_logro !== undefined ? 'Promedio del curso: ' + fmt(d.comparacion_curso.promedio_curso_logro) : d.total_correctas + ' de ' + d.total_preguntas + ' correctas'"
                  explicacion="Preguntas correctas dividido por el total de preguntas de la actividad." />
                <app-stat-tile etiqueta="Tiempo en la actividad" icono="clock" [valor]="d.finalizo && d.tiempo_total_segundos ? duracion(d.tiempo_total_segundos) : null"
                  [detalle]="d.es_papel ? 'En papel no se mide el tiempo' : d.finalizo ? 'Entre que entró y envió la actividad' : 'No envió la actividad'"
                  explicacion="Tiempo que registró el juego. En el juego se puede explorar libremente: es una pista de contexto, no mide esfuerzo ni cuánto le costó cada pregunta, y no influye en el logro ni en la prioridad." />
              </div>
              <div class="dos">
                <app-card titulo="Logro por eje temático" descripcion="De menor a mayor logro.">
                  <app-bar-list [items]="ejes()" etiqueta="Logro por eje temático" />
                </app-card>
                <app-card titulo="Logro por objetivo de aprendizaje" descripcion="Cada objetivo muestra cuántas preguntas respaldan su porcentaje.">
                  <app-bar-list [items]="objetivos()" etiqueta="Logro por objetivo de aprendizaje" />
                </app-card>
              </div>
              @if (d.finalizo) {
                <app-card titulo="Recomendaciones para este estudiante" descripcion="Lo mismo que ve el estudiante en su pantalla de resultados.">
                  @if (d.recomendaciones_ia; as ia) {
                    <app-recomendaciones-ia [datos]="ia" audiencia="estudiante" origen="los resultados de este estudiante" [revision]="d.revision_preguntas" [preguntasCurso]="preguntasCurso()" />
                  } @else if (d.recomendaciones.length) {
                    <ul class="reglas">
                      @for (r of d.recomendaciones; track $index) {
                        <li><strong>{{ r.titulo }}</strong>@if (r.tema) { <span class="chip">{{ r.tema }}</span> }<span>{{ r.mensaje }}</span></li>
                      }
                    </ul>
                  } @else {
                    <p class="tenue">Sin recomendaciones para mostrar.</p>
                  }
                </app-card>
                <app-card titulo="Buenas prácticas observadas" descripcion="A partir de los intentos que registró el juego.">
                  <app-buenas-practicas [items]="d.buenas_practicas" vacio="El juego no registró nada destacable sobre cómo respondió." />
                </app-card>
                <app-refuerzo-docente [idSesion]="idSesion" [idUsuario]="idUsuario" />
              }
            </div>
          }
          @case ('respuestas') {
            <div id="informe-panel-respuestas" role="tabpanel" aria-labelledby="informe-respuestas" tabindex="0" class="panel">
              <app-revision-lista [preguntas]="d.revision_preguntas" perspectiva="docente" [papel]="!!d.es_papel" />
            </div>
          }
          @case ('interaccion') {
            <div id="informe-panel-interaccion" role="tabpanel" aria-labelledby="informe-interaccion" tabindex="0" class="panel">
              <p class="nota-metodo">Aquí se muestra lo que registró el juego. Los segundos son marcas del cliente y no miden tiempo de resolución, y cambiar de respuesta no demuestra por sí solo comprensión ni confusión.</p>
              @if (errorInteraccion()) {
                <app-error-state mensaje="No pudimos cargar la interacción de este estudiante." (reintentar)="cargarInteraccion()" />
              } @else if (!interaccion()) {
                <app-skeleton variante="row" [cantidad]="6" />
              } @else {
                <div class="tabla-marco">
                  <table class="tabla tabla-apilada">
                    <caption class="sr-only">Interacción del estudiante con cada pregunta</caption>
                    <thead><tr><th scope="col">Pregunta</th><th scope="col">Primera respuesta</th><th scope="col">Respuesta final</th><th scope="col" class="num-col">Cambios</th><th scope="col" class="num-col">Veces que la abrió</th><th scope="col"><span class="sr-only">Detalle</span></th></tr></thead>
                    <tbody>
                      @for (p of interaccion()!.preguntas; track p.id_pregunta) {
                        <tr>
                          <th scope="row" class="nombre" data-etiqueta="Pregunta">Pregunta {{ p.numero }}</th>
                          <td data-etiqueta="Primera respuesta">
                            @if (p.primera) { <span class="resp"><app-math-text [text]="p.primera.texto ?? ''" /> @if (p.primera.es_correcta !== null) { <app-status-pill [texto]="p.primera.es_correcta ? 'Correcta' : 'Incorrecta'" [tono]="p.primera.es_correcta ? 'success' : 'danger'" /> }</span> }
                            @else { <span class="tenue">{{ p.hay_eventos ? 'No se puede determinar' : 'Sin registro' }}</span> }
                          </td>
                          <td data-etiqueta="Respuesta final">
                            @if (p.final) { <span class="resp"><app-math-text [text]="p.final.texto ?? ''" /> @if (p.final.es_correcta !== null) { <app-status-pill [texto]="p.final.es_correcta ? 'Correcta' : 'Incorrecta'" [tono]="p.final.es_correcta ? 'success' : 'danger'" /> }</span> }
                            @else { <span class="tenue">Sin respuesta</span> }
                          </td>
                          <td data-etiqueta="Cambios" class="num-col num">{{ p.n_cambios === null ? '—' : p.n_cambios }}</td>
                          <td data-etiqueta="Veces que la abrió" class="num-col num">{{ p.aperturas }}</td>
                          <td data-etiqueta="">
                            @if (p.hay_eventos) {
                              <button type="button" class="btn btn-ghost btn-sm" [attr.aria-expanded]="abierta() === p.id_pregunta" (click)="alternar(p.id_pregunta)">
                                {{ abierta() === p.id_pregunta ? 'Ocultar secuencia' : 'Ver secuencia' }}
                              </button>
                            }
                          </td>
                        </tr>
                        @if (abierta() === p.id_pregunta) {
                          <tr class="detalle"><td colspan="6">
                            <p class="cambio">{{ cambio(p.clasificacion) }}</p>
                            <app-interaction-evidence [ariaLabel]="'Secuencia registrada de la pregunta ' + p.numero"
                              [evidence]="evidencias().get(p.id_pregunta)?.datos ?? null" [loading]="evidencias().get(p.id_pregunta)?.estado === 'cargando'"
                              [error]="evidencias().get(p.id_pregunta)?.estado === 'error' ? 'No pudimos cargar la secuencia de esta pregunta.' : ''" />
                          </td></tr>
                        }
                      }
                    </tbody>
                  </table>
                </div>
              }
            </div>
          }
        }
      } @else {
        <app-skeleton variante="tile" [cantidad]="4" />
      }
    </div>
  `,
  styles: `
    .aviso { margin: 0 0 var(--space-m); padding: var(--space-xs) var(--space-s); border-left: 3px solid var(--color-warning); border-radius: 0 var(--radius-control) var(--radius-control) 0; background: var(--color-warning-soft); color: var(--color-warning-ink); }
    .panel { display: grid; gap: var(--space-m); margin-top: var(--space-m); }
    .indicadores { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(14rem, 100%), 1fr)); gap: var(--space-m); }
    .dos { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(22rem, 100%), 1fr)); gap: var(--space-m); }
    .nombre { font-size: 0.9375rem; font-weight: 600; letter-spacing: 0; text-transform: none; white-space: nowrap; color: var(--color-ink); }
    .resp { display: inline-flex; flex-wrap: wrap; align-items: center; gap: var(--space-2xs); }
    .tenue { color: var(--color-ink-muted); }
    .reglas { display: grid; gap: var(--space-xs); margin: 0; padding: 0; list-style: none; }
    .reglas li { display: grid; gap: var(--space-3xs); padding-left: var(--space-s); border-left: 3px solid var(--color-primary-soft); }
    .reglas li span:last-child { color: var(--color-ink-muted); }
    .detalle td { padding: var(--space-xs) var(--space-m); background: var(--color-surface-muted); }
    .cambio { margin: 0 0 var(--space-2xs); font-weight: 600; }
  `,
})
export class DocenteAlumnoReporteComponent {
  private readonly api = inject(AnaliticaService);
  private readonly route = inject(ActivatedRoute);

  protected readonly idSesion = Number(this.route.snapshot.paramMap.get('idSesion'));
  protected readonly idUsuario = Number(this.route.snapshot.paramMap.get('idUsuario'));

  protected readonly datos = signal<AnaliticaEstudiante | null>(null);
  protected readonly error = signal(false);
  protected readonly pestana = signal('resumen');
  protected readonly interaccion = signal<ResumenInteraccionEstudiante | null>(null);
  protected readonly errorInteraccion = signal(false);
  protected readonly abierta = signal<number | null>(null);
  protected readonly evidencias = signal<ReadonlyMap<number, Evidencia>>(new Map());

  protected readonly pestanas = [
    { id: 'resumen', label: 'Resumen' },
    { id: 'respuestas', label: 'Respuestas' },
    { id: 'interaccion', label: 'Interacción' },
  ];
  /** En una prueba en papel no hay interacción que mostrar. */
  protected readonly pestanasPapel = this.pestanas.filter(p => p.id !== 'interaccion');

  protected readonly ejes = computed<BarItem[]>(() => (this.datos()?.desempeno_por_eje ?? []).map(e => ({
    id: e.id_eje, etiqueta: e.nombre_eje, valor: e.porcentaje_logro, detalle: textoAciertos(e.n_correctas, e.n_preguntas),
  })));
  protected readonly objetivos = computed<BarItem[]>(() => (this.datos()?.desempeno_por_oa ?? []).map(o => ({
    id: o.id_oa, etiqueta: o.codigo_oa ?? 'Objetivo', valor: o.porcentaje_logro,
    detalle: `${textoAciertos(o.n_correctas, o.n_preguntas)} · ${o.descripcion_oa}`,
  })));

  protected readonly preguntasCurso = signal<DesempenoCursoPreguntaItem[]>([]);
  protected readonly fmt = formatearPorcentaje;
  protected readonly tono = tonoPorLogro;
  protected readonly duracion = formatearDuracion;
  protected cambio = (c: ClasificacionTransicion) => CAMBIO[c];

  constructor() {
    this.cargar();
    // La interacción se pide solo cuando se abre esa pestaña.
    effect(() => {
      if (this.pestana() === 'interaccion' && !untracked(() => this.interaccion())) untracked(() => this.cargarInteraccion());
    });
  }

  protected cargar(): void {
    this.error.set(false);
    this.api.getAnaliticaAlumnoParaDocente(this.idSesion, this.idUsuario).subscribe({
      next: d => { this.datos.set(d); if (d.recomendaciones_ia) this.cargarCurso(); },
      error: () => this.error.set(true),
    });
  }

  /** Para decir si el error de este estudiante es individual o del curso. Si falla, el informe se muestra igual. */
  private cargarCurso(): void {
    if (this.preguntasCurso().length) return;
    this.api.getAnaliticaCurso(this.idSesion).subscribe({
      next: c => this.preguntasCurso.set(c.analisis_preguntas),
      error: () => undefined,
    });
  }

  protected cargarInteraccion(): void {
    this.errorInteraccion.set(false);
    this.api.getResumenInteracciones(this.idSesion, this.idUsuario).subscribe({
      next: r => this.interaccion.set(r),
      error: () => this.errorInteraccion.set(true),
    });
  }

  protected alternar(idPregunta: number): void {
    if (this.abierta() === idPregunta) {
      this.abierta.set(null);
      return;
    }
    this.abierta.set(idPregunta);
    if (this.evidencias().get(idPregunta)?.estado === 'listo') return;
    this.guardar(idPregunta, { estado: 'cargando', datos: null });
    this.api.getEvidenciaInteraccionPregunta(this.idSesion, this.idUsuario, idPregunta).subscribe({
      next: datos => this.guardar(idPregunta, { estado: 'listo', datos }),
      error: () => this.guardar(idPregunta, { estado: 'error', datos: null }),
    });
  }

  private guardar(id: number, valor: Evidencia): void {
    this.evidencias.set(new Map(this.evidencias()).set(id, valor));
  }
}
