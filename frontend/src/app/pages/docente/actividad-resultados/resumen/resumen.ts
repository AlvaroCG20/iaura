import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { formatearDuracion } from '../../../../core/utils/duracion';
import { formatearPorcentaje, tonoPorLogro } from '../../../../shared/charts/logro';
import { DistributionBarComponent } from '../../../../shared/charts/distribution-bar/distribution-bar';
import { IconComponent } from '../../../../shared/ui/icon/icon';
import { CardComponent } from '../../../../shared/ui/card/card';
import { SkeletonComponent } from '../../../../shared/ui/skeleton/skeleton';
import { StatTileComponent } from '../../../../shared/ui/stat-tile/stat-tile';
import { BuenasPracticasComponent } from '../../../../shared/recomendaciones/buenas-practicas';
import { GenerarRecomendacionesComponent } from '../../../../shared/recomendaciones/generar-recomendaciones';
import { RefuerzoDocenteComponent } from '../../../../shared/refuerzo/refuerzo-docente';
import { RecomendacionesIaComponent } from '../../../../shared/recomendaciones/recomendaciones-ia';
import { ActividadResultadosStore } from '../actividad-resultados.store';

/** Nivel 1: qué ocurrió. Cifras con su base, distribución del curso y los tres focos más claros. */
@Component({
  selector: 'app-resultados-resumen',
  imports: [RouterLink, CardComponent, StatTileComponent, DistributionBarComponent, IconComponent, SkeletonComponent,
    BuenasPracticasComponent, GenerarRecomendacionesComponent, RecomendacionesIaComponent, RefuerzoDocenteComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (store.curso(); as c) {
      <div class="indicadores">
        <app-stat-tile etiqueta="Estudiantes que participaron" icono="users" [valor]="c.n_ingresaron"
          [detalle]="'de ' + c.n_matriculados + ' matriculados · enviaron la actividad'" />
        <app-stat-tile etiqueta="Logro promedio" icono="target" [tono]="tonoLogro()" [valor]="fmt(c.promedio_porcentaje_logro)"
          [detalle]="'Mediana ' + fmt(c.mediana_porcentaje_logro) + ' · ' + c.n_alumnos_considerados + ' estudiantes considerados'"
          explicacion="Porcentaje de preguntas acertadas sobre el total de la actividad, promediado entre los estudiantes considerados. Mira también la distribución: el promedio no muestra las diferencias entre estudiantes." />
        <app-stat-tile etiqueta="Objetivos por reforzar" icono="book-open" tono="warning"
          [valor]="store.exploracion() ? store.oasPorReforzar().length : null"
          [detalle]="store.exploracion() ? 'de ' + store.exploracion()!.oas.length + ' objetivos · logro bajo ' + store.umbral() + ' %' : 'Calculando…'"
          explicacion="Objetivos de aprendizaje cuyo logro promedio está por debajo del umbral de revisión. Un OA puede compartir preguntas con otros, por eso no conviene sumarlos." />
        <app-stat-tile etiqueta="Estudiantes con prioridad de revisión" icono="users" tono="danger"
          [valor]="store.exploracion() ? store.estudiantesPrioridadAlta().length : null"
          [detalle]="store.exploracion() ? 'de ' + store.exploracion()!.n_estudiantes + ' considerados' : 'Calculando…'"
          explicacion="Prioridad alta: estudiantes con un logro general menor a 50 % en la actividad. Se calcula solo con el logro general." />
        <app-stat-tile etiqueta="Tiempo promedio" icono="clock" [valor]="c.promedio_tiempo_segundos > 0 ? duracion(c.promedio_tiempo_segundos) : null"
          [detalle]="c.es_papel ? 'En papel no se mide el tiempo' : c.promedio_tiempo_segundos > 0 ? 'Por estudiante, entre que entró y envió la actividad' : 'El juego no registró tiempos'"
          explicacion="Promedio del tiempo que registró el juego para los estudiantes considerados (los mismos de la población elegida arriba). En el juego se puede explorar libremente: sirve para planificar el tiempo de clase, no mide esfuerzo ni dificultad, y no influye en el logro ni en la prioridad." />
      </div>

      <div class="dos-columnas">
        <app-card titulo="Cómo se distribuyen los resultados"
          explicacion="Cuenta cuántos estudiantes quedaron en cada tramo de logro, para ver diferencias que el promedio esconde.">
          <app-distribution-bar [distribucion]="c.distribucion_logro" />
          <p class="rango num">Logro mínimo {{ fmt(c.min_porcentaje_logro) }} · mediana {{ fmt(c.mediana_porcentaje_logro) }} · máximo {{ fmt(c.max_porcentaje_logro) }}</p>
        </app-card>

        <app-card titulo="Lo primero que conviene mirar" descripcion="Los focos con menor logro en esta actividad.">
          <ul class="hallazgos">
            @if (ejeDebil(); as e) {
              <li><app-icon name="chart-column" /><span>El eje con menor logro es <strong>{{ e.nombre_eje }}</strong> ({{ fmt(e.promedio_logro) }}). <a routerLink="../objetivos" [queryParams]="{ eje: e.nombre_eje }">Ver sus objetivos</a></span></li>
            }
            @if (oaDebil(); as o) {
              <li><app-icon name="target" /><span>El objetivo más débil es <strong>{{ o.codigo }}</strong> ({{ fmt(o.logro) }}): {{ o.descripcion }} <a routerLink="../objetivos" [queryParams]="{ oa: o.id_oa }">Ver detalle</a></span></li>
            }
            @if (preguntaDebil(); as p) {
              <li><app-icon name="list-checks" /><span>La pregunta <strong>{{ p.numero_pregunta ?? p.id_pregunta }}</strong> tuvo el menor acierto ({{ fmt(p.tasa_acierto_pct) }}). <a routerLink="../preguntas" [queryParams]="{ pregunta: p.id_pregunta }">Analizar la pregunta</a></span></li>
            }
          </ul>
        </app-card>
      </div>

      <app-card titulo="Recomendaciones para el curso"
        descripcion="Sugerencias para planificar el refuerzo. La decisión pedagógica es tuya.">
        <app-generar-recomendaciones acciones [idSesion]="store.idSesion()" [hayDatos]="!!c.recomendaciones_ia" (generado)="store.recargarCurso()" />
        @if (c.recomendaciones_ia; as ia) {
          <app-recomendaciones-ia [datos]="ia" audiencia="curso" origen="los resultados del curso" [preguntasCurso]="c.analisis_preguntas" [distribucion]="c.distribucion_logro" [enlazarPreguntas]="true" [idSesion]="store.idSesion()" />
        } @else {
          <p class="sin-ia">Todavía no hay recomendaciones redactadas con IA para esta actividad. Estas sugerencias se basan en reglas simples sobre los resultados.</p>
          <ul class="sugerencias">
            @for (r of c.recomendaciones_pedagogicas; track r.titulo) {
              <li><strong>{{ r.titulo }}</strong><span>{{ r.descripcion }}</span></li>
            }
          </ul>
        }
      </app-card>

      <app-card titulo="Hábitos del curso"
        descripcion="Qué conviene practicar en clase, a partir de los intentos que registró el juego."
        explicacion="Se calculan con quienes enviaron la actividad, en la población que elegiste arriba. Una pregunta con muchos cambios de respuesta puede ser ambigua, pero también puede ser difícil: son pistas para revisar, no conclusiones.">
        <app-buenas-practicas [items]="c.buenas_practicas" bloque="habitos" [vacio]="c.es_papel ? 'En una prueba en papel no se miden hábitos de interacción (tiempos, recorrido ni cambios de respuesta).' : 'El juego no registró nada destacable sobre los hábitos del curso.'" />
      </app-card>

      <app-card titulo="Diseño de la actividad"
        descripcion="Qué conviene revisar de las preguntas o del juego para la próxima vez."
        explicacion="Una pregunta con muchos cambios de respuesta puede ser ambigua, pero también puede ser difícil; una pregunta a la que llegaron pocos puede depender de dónde está en el juego. Son pistas para revisar, no conclusiones.">
        <app-buenas-practicas [items]="c.buenas_practicas" bloque="diseno" [enlacePreguntas]="true" [vacio]="c.es_papel ? 'En una prueba en papel no se miden estos indicadores; revisa el acierto y las alternativas elegidas en la pestaña Preguntas.' : 'El juego no registró nada destacable sobre el diseño de la actividad.'" />
      </app-card>

      <app-refuerzo-docente [idSesion]="store.idSesion()" />
    } @else {
      <app-skeleton variante="tile" [cantidad]="4" />
    }
  `,
  styles: `
    :host { display: grid; gap: var(--space-m); }
    .indicadores { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(15rem, 100%), 1fr)); gap: var(--space-m); }
    .dos-columnas { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(20rem, 100%), 1fr)); gap: var(--space-m); }
    .rango { margin: var(--space-s) 0 0; color: var(--color-ink-muted); font-size: var(--step--1); }
    .hallazgos, .sugerencias { display: grid; gap: var(--space-s); margin: 0; padding: 0; list-style: none; }
    .hallazgos li { display: flex; gap: var(--space-xs); align-items: flex-start; }
    .hallazgos app-icon { margin-top: 0.15rem; color: var(--color-primary); }
    .sugerencias li { display: grid; gap: var(--space-3xs); padding-left: var(--space-s); border-left: 3px solid var(--color-primary-soft); }
    .sugerencias span { color: var(--color-ink-muted); }
    .sin-ia { margin: 0 0 var(--space-s); color: var(--color-ink-muted); }
  `,
})
export class ResumenResultadosComponent {
  protected readonly store = inject(ActividadResultadosStore);
  protected readonly fmt = formatearPorcentaje;
  protected readonly duracion = formatearDuracion;

  protected readonly tonoLogro = computed(() => tonoPorLogro(this.store.curso()?.promedio_porcentaje_logro));
  protected readonly ejeDebil = computed(() =>
    [...(this.store.curso()?.desempeno_por_eje ?? [])].sort((a, b) => a.promedio_logro - b.promedio_logro)[0] ?? null);
  protected readonly oaDebil = computed(() =>
    [...(this.store.exploracion()?.oas ?? [])].filter(o => o.logro !== null).sort((a, b) => a.logro! - b.logro!)[0] ?? null);
  protected readonly preguntaDebil = computed(() =>
    [...(this.store.curso()?.analisis_preguntas ?? [])].sort((a, b) => a.tasa_acierto_pct - b.tasa_acierto_pct)[0] ?? null);
}
