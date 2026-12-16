import { ChangeDetectionStrategy, ChangeDetectorRef, Component, ElementRef, OnDestroy, OnInit, ViewChild, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { etiquetar } from '../../../../core/i18n/etiquetas';
import {
  ContextualizacionesSesionResponse,
  ContextualizacionItem,
  EstadoTrabajoContextualizacion,
} from '../../../../core/models/ia.model';
import { IaService } from '../../../../core/services/ia.service';
import { SesionService } from '../../../../core/services/sesion.service';
import { MathTextComponent } from '../../../../shared/components/math-text/math-text';
import { IconComponent } from '../../../../shared/ui/icon/icon';
import { Migaja, PageHeaderComponent } from '../../../../shared/ui/page-header/page-header';
import { StatusPillComponent } from '../../../../shared/ui/status-pill/status-pill';

/**
 * Página de contextualización con IA de una sesión. Es una sección propia (no una pestaña de los resultados): se puede
 * usar con la actividad abierta, cuando todavía no hay resultados. La generación, el sondeo de progreso, los filtros y los
 * diálogos son los de la versión anterior de esta herramienta.
 */
@Component({
  selector: 'app-contextualizacion-workspace',
  imports: [FormsModule, RouterLink, MathTextComponent, StatusPillComponent, IconComponent, PageHeaderComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'page' },
  templateUrl: './contextualizacion-workspace.html',
  styleUrl: './contextualizacion-workspace.css',
})
export class ContextualizacionWorkspaceComponent implements OnInit, OnDestroy {
  @ViewChild('confirmDialog') confirmDialog?: ElementRef<HTMLDialogElement>;
  @ViewChild('editorDialog') editorDialog?: ElementRef<HTMLDialogElement>;

  private readonly route = inject(ActivatedRoute);
  private readonly iaService = inject(IaService);
  private readonly cdr = inject(ChangeDetectorRef);

  idSesion = 0;
  protected readonly subtitulo = signal('');
  protected readonly migajas = signal<Migaja[]>([{ label: 'Contextualización IA', link: '/docente/contextualizacion' }, { label: 'Sesión' }]);

  /** La sesión sigue abierta: solo entonces se puede generar, editar y aprobar. */
  protected sesionEnCurso(): boolean {
    return !!this.ctxData && !this.ctxData.sesion_cerrada;
  }
  protected estadoResuelto(): boolean {
    return !!this.ctxData;
  }

  ctxData: ContextualizacionesSesionResponse | null = null;
  trabajoProgreso: EstadoTrabajoContextualizacion | null = null;
  pollingTimer: any = null;
  loadingCtx = false;
  errorCtx = '';
  eliminandoCtx = false;

  /** Mientras la IA genera (tarda varios minutos) la sesión no se cierra por inactividad. */
  private readonly sesionService = inject(SesionService);
  private liberarSesion: (() => void) | null = null;
  private generando = false;
  get generandoCtx(): boolean {
    return this.generando;
  }
  set generandoCtx(valor: boolean) {
    this.generando = valor;
    if (valor && !this.liberarSesion) this.liberarSesion = this.sesionService.mantenerActiva();
    if (!valor) { this.liberarSesion?.(); this.liberarSesion = null; }
  }

  // Filtros combinados multi-criterio
  filtroPreguntas: Set<number> = new Set<number>(); // números de pregunta seleccionados
  filtroCategorias: Set<number> = new Set<number>(); // IDs de categorías seleccionadas
  filtroEstados: Set<string> = new Set<string>(); // 'aprobada', 'generada', 'rechazada', 'fallida'
  limitePlantillas = 12;

  uiMessage: { type: 'success' | 'error' | 'info'; text: string } | null = null;
  confirmState: { title: string; description: string; actionLabel: string; destructive: boolean; action: () => void } | null = null;
  editorState: { mode: 'edit' | 'reject'; plantilla: ContextualizacionItem; value: string } | null = null;

  ngOnInit(): void {
    this.idSesion = Number(this.route.snapshot.paramMap.get('id'));
    this.cargarContextualizaciones();
  }

  ngOnDestroy(): void {
    this.detenerPolling();
    this.generandoCtx = false;   // libera el bloqueo de sesión si se sale mientras se generaba
  }

  etiqueta(estado: string) {
    return etiquetar('plantilla', estado);
  }

  /** A, B, C… para las alternativas de las preguntas base. */
  letra(indice: number): string {
    return String.fromCharCode(65 + indice);
  }

  cargarContextualizaciones(): void {
    this.loadingCtx = true;
    this.errorCtx = '';
    this.iaService.getContextualizacionesSesion(this.idSesion).subscribe({
      next: res => {
        this.ctxData = res;
        this.subtitulo.set([res.nombre_actividad, res.nombre_curso, `Sala ${res.codigo_sesion}`].filter(Boolean).join(' · '));
        this.migajas.set([
          { label: 'Contextualización IA', link: '/docente/contextualizacion' },
          { label: res.nombre_actividad || `Sesión ${this.idSesion}` },
        ]);
        this.limitePlantillas = 12;
        this.loadingCtx = false;
        this.cdr.markForCheck();
      },
      error: () => {
        this.errorCtx = 'No se pudo cargar el catálogo. Revisa la conexión e intenta nuevamente.';
        this.loadingCtx = false;
        this.cdr.markForCheck();
      },
    });

    this.verificarProgresoActual();
  }

  verificarProgresoActual(): void {
    this.iaService.consultarProgreso(this.idSesion).subscribe({
      next: estado => {
        if (estado && estado.estado === 'en_progreso') {
          this.trabajoProgreso = estado;
          this.generandoCtx = true;
          this.iniciarPolling();
        } else {
          this.trabajoProgreso = estado;
        }
        this.cdr.markForCheck();
      },
    });
  }

  iniciarPolling(): void {
    this.detenerPolling();
    this.pollingTimer = setInterval(() => {
      this.iaService.consultarProgreso(this.idSesion).subscribe({
        next: estado => {
          this.trabajoProgreso = estado;
          if (!estado || estado.estado !== 'en_progreso') {
            this.generandoCtx = false;
            this.detenerPolling();
            this.cargarContextualizaciones();
          }
          this.cdr.markForCheck();
        },
      });
    }, 2000);
  }

  detenerPolling(): void {
    if (this.pollingTimer) {
      clearInterval(this.pollingTimer);
      this.pollingTimer = null;
    }
  }

  /** Genera las plantillas que faltan; con plantillas ya creadas es «Regenerar»: rehace las rechazadas y fallidas y conserva el resto. */
  generarContextualizaciones(): void {
    this.generandoCtx = true;
    this.uiMessage = null;
    this.iaService.iniciarContextualizacion(this.idSesion, false).subscribe({
      next: estado => {
        this.trabajoProgreso = estado;
        this.iniciarPolling();
        this.cdr.markForCheck();
      },
      error: err => {
        this.generandoCtx = false;
        this.showMessage('error', 'No se pudo iniciar la contextualización. ' + (err.error?.detail || 'Intenta nuevamente.'));
        this.cdr.markForCheck();
      },
    });
  }

  eliminarPlantillas(): void {
    const total = this.ctxData?.total_plantillas ?? 0;
    this.openConfirmation(
      'Eliminar todas las plantillas',
      `Se borrarán las ${total} plantillas (aprobadas, pendientes, rechazadas y fallidas) y las asignaciones que se calcularon con ellas. `
        + 'La actividad volverá al estado inicial y los estudiantes recibirán las preguntas originales. Esta acción no se puede deshacer.',
      'Eliminar todas',
      () => this.ejecutarEliminacion(),
      true,
    );
  }

  private ejecutarEliminacion(): void {
    this.eliminandoCtx = true;
    this.uiMessage = null;
    this.iaService.eliminarPlantillas(this.idSesion).subscribe({
      next: res => {
        this.eliminandoCtx = false;
        this.limpiarTodosLosFiltros();
        this.cargarContextualizaciones();
        this.showMessage('success', res.message);
      },
      error: err => {
        this.eliminandoCtx = false;
        this.showMessage('error', 'No se pudieron eliminar las plantillas. ' + (err.error?.detail || 'Intenta nuevamente.'));
      },
    });
  }

  cancelarGeneracion(): void {
    if (!this.trabajoProgreso) return;
    this.openConfirmation(
      'Cancelar generación en curso',
      'Se conservarán las plantillas que ya hayan terminado de procesarse.',
      'Cancelar generación',
      () => this.ejecutarCancelacion(),
      true,
    );
  }

  private ejecutarCancelacion(): void {
    if (!this.trabajoProgreso) return;
    this.iaService.cancelarTrabajo(this.trabajoProgreso.id_trabajo).subscribe({
      next: () => {
        this.generandoCtx = false;
        this.detenerPolling();
        this.verificarProgresoActual();
        this.showMessage('info', 'La generación fue cancelada. Se conservaron los resultados ya procesados.');
      },
      error: () => this.showMessage('error', 'No se pudo cancelar la generación. Intenta nuevamente.'),
    });
  }

  exportarPlantillas(): void {
    this.iaService.exportarPlantillasJson(this.idSesion).subscribe({
      next: data => {
        const jsonStr = JSON.stringify(data, null, 2);
        const blob = new Blob([jsonStr], { type: 'application/json' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `plantillas_actividad_${data.id_actividad}.json`;
        a.click();
        window.URL.revokeObjectURL(url);
      },
      error: () => this.showMessage('error', 'No se pudieron exportar las plantillas.'),
    });
  }

  importarPlantillas(event: any): void {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e: any) => {
      try {
        const payload = JSON.parse(e.target.result);
        if (!payload.plantillas || !Array.isArray(payload.plantillas)) {
          this.showMessage('error', 'El archivo no contiene una lista válida de plantillas.');
          return;
        }
        this.loadingCtx = true;
        this.iaService.importarPlantillasJson(this.idSesion, payload.plantillas).subscribe({
          next: res => {
            this.showMessage('success', res.message || 'Las plantillas se importaron correctamente.');
            this.cargarContextualizaciones();
          },
          error: () => {
            this.showMessage('error', 'No se pudieron importar las plantillas. Revisa el archivo e intenta nuevamente.');
            this.loadingCtx = false;
            this.cdr.markForCheck();
          },
        });
      } catch (err) {
        this.showMessage('error', 'No se pudo leer el archivo JSON seleccionado.');
      }
    };
    reader.readAsText(file);
  }

  aprobarCategoriaLote(idCategoria: number, nombreCategoria: string): void {
    this.openConfirmation(
      `Aprobar categoría ${nombreCategoria}`,
      'Todas las plantillas generadas de esta categoría quedarán disponibles para las asignaciones.',
      'Aprobar categoría',
      () => this.ejecutarAprobacionCategoria(idCategoria),
    );
  }

  private ejecutarAprobacionCategoria(idCategoria: number): void {
    this.loadingCtx = true;
    this.iaService.aprobarCategoriaLote(this.idSesion, idCategoria).subscribe({
      next: () => {
        this.cargarContextualizaciones();
      },
      error: () => {
        this.showMessage('error', 'No se pudo aprobar la categoría. Intenta nuevamente.');
        this.loadingCtx = false;
        this.cdr.markForCheck();
      },
    });
  }

  cambiarEstadoPlantilla(plantilla: ContextualizacionItem, nuevoEstado: 'aprobada' | 'rechazada'): void {
    if (nuevoEstado === 'rechazada') {
      this.editorState = { mode: 'reject', plantilla, value: 'Incoherencia semántica' };
      this.editorDialog?.nativeElement.showModal();
      return;
    }

    this.iaService.actualizarPlantilla(this.idSesion, plantilla.id_contextualizacion, {
      estado: nuevoEstado,
    }).subscribe({
      next: () => {
        this.cargarContextualizaciones();
      },
      error: () => {
        this.showMessage('error', 'No se pudo actualizar la plantilla.');
      },
    });
  }

  editarPlantillaPrompt(plantilla: ContextualizacionItem): void {
    this.editorState = { mode: 'edit', plantilla, value: plantilla.enunciado_plantilla };
    this.editorDialog?.nativeElement.showModal();
  }

  guardarEditor(): void {
    if (!this.editorState || !this.editorState.value.trim()) return;
    const { mode, plantilla, value } = this.editorState;
    const cambios = mode === 'edit'
      ? { pregunta_ctx: value.trim(), estado: 'aprobada' }
      : { estado: 'rechazada', motivo_rechazo: value.trim() };
    this.iaService.actualizarPlantilla(this.idSesion, plantilla.id_contextualizacion, cambios).subscribe({
      next: () => {
        this.cerrarEditor();
        this.cargarContextualizaciones();
        this.showMessage('success', mode === 'edit' ? 'Plantilla editada y aprobada.' : 'Plantilla rechazada con su motivo.');
      },
      error: () => this.showMessage('error', 'No se pudieron guardar los cambios de la plantilla.'),
    });
  }

  cerrarEditor(): void {
    this.editorDialog?.nativeElement.close();
    this.editorState = null;
  }

  // Catálogos de opciones para los filtros
  get preguntasDisponibles(): number[] {
    if (!this.ctxData) return [];
    const nums = new Set<number>();
    for (const p of this.ctxData.plantillas) {
      nums.add(p.numero_pregunta || p.id_pregunta);
    }
    return Array.from(nums).sort((a, b) => a - b);
  }

  get categoriasDisponibles(): { id_categoria: number; nombre: string }[] {
    if (!this.ctxData) return [];
    const map = new Map<number, string>();
    for (const p of this.ctxData.plantillas) {
      if (p.id_categoria !== null && !map.has(p.id_categoria)) {
        map.set(p.id_categoria, p.nombre_categoria);
      }
    }
    return Array.from(map.entries())
      .map(([id_categoria, nombre]) => ({ id_categoria, nombre }))
      .sort((a, b) => a.nombre.localeCompare(b.nombre));
  }

  readonly estadosDisponibles = [
    { key: 'aprobada', label: 'Aprobadas' },
    { key: 'generada', label: 'Pendientes' },
    { key: 'rechazada', label: 'Rechazadas' },
    { key: 'fallida', label: 'Fallidas' },
  ];

  // Alternar selección de un filtro específico (permite elegir 1 o más a la vez)
  toggleFiltroPregunta(num: number): void {
    if (this.filtroPreguntas.has(num)) {
      this.filtroPreguntas.delete(num);
    } else {
      this.filtroPreguntas.add(num);
    }
    this.limitePlantillas = 12;
  }

  toggleFiltroCategoria(idCat: number): void {
    if (this.filtroCategorias.has(idCat)) {
      this.filtroCategorias.delete(idCat);
    } else {
      this.filtroCategorias.add(idCat);
    }
    this.limitePlantillas = 12;
  }

  toggleFiltroEstado(estado: string): void {
    if (this.filtroEstados.has(estado)) {
      this.filtroEstados.delete(estado);
    } else {
      this.filtroEstados.add(estado);
    }
    this.limitePlantillas = 12;
  }

  limpiarTodosLosFiltros(): void {
    this.filtroPreguntas.clear();
    this.filtroCategorias.clear();
    this.filtroEstados.clear();
    this.limitePlantillas = 12;
  }

  get hayFiltrosActivos(): boolean {
    return this.filtroPreguntas.size > 0 || this.filtroCategorias.size > 0 || this.filtroEstados.size > 0;
  }

  // Filtrado combinado multi-criterio
  get plantillasFiltradas(): ContextualizacionItem[] {
    if (!this.ctxData) return [];
    return this.ctxData.plantillas.filter(p => {
      // 1. Filtro por número de pregunta
      if (this.filtroPreguntas.size > 0) {
        const num = p.numero_pregunta || p.id_pregunta;
        if (!this.filtroPreguntas.has(num)) {
          return false;
        }
      }

      // 2. Filtro por categoría
      if (this.filtroCategorias.size > 0) {
        if (p.id_categoria === null || !this.filtroCategorias.has(p.id_categoria)) {
          return false;
        }
      }

      // 3. Filtro por estado
      if (this.filtroEstados.size > 0) {
        if (!this.filtroEstados.has(p.estado)) {
          return false;
        }
      }

      return true;
    });
  }

  get plantillasVisibles(): ContextualizacionItem[] {
    return this.plantillasFiltradas.slice(0, this.limitePlantillas);
  }

  mostrarMasPlantillas(): void {
    this.limitePlantillas += 12;
  }

  aprobarSeleccionadasFiltradas(): void {
    const candidatas = this.plantillasFiltradas.filter(p => p.estado !== 'aprobada');
    if (candidatas.length === 0) {
      this.showMessage('info', 'La selección actual no contiene plantillas pendientes de aprobación.');
      return;
    }
    this.openConfirmation(
      `Aprobar ${candidatas.length} plantillas`,
      'Solo se aprobarán las plantillas visibles con los filtros actuales.',
      `Aprobar ${candidatas.length} plantillas`,
      () => this.ejecutarAprobacionFiltrada(candidatas),
    );
  }

  private ejecutarAprobacionFiltrada(candidatas: ContextualizacionItem[]): void {
    this.loadingCtx = true;
    const ids = candidatas.map(c => c.id_contextualizacion);
    this.iaService.aprobarPlantillasLote(this.idSesion, ids).subscribe({
      next: respuesta => {
        this.showMessage('success', respuesta.message);
        this.cargarContextualizaciones();
      },
      error: err => {
        this.showMessage('error', err.error?.detail || 'No se pudieron aprobar las plantillas seleccionadas.');
        this.loadingCtx = false;
        this.cdr.markForCheck();
      },
    });
  }

  openConfirmation(title: string, description: string, actionLabel: string, action: () => void, destructive = false): void {
    this.confirmState = { title, description, actionLabel, destructive, action };
    this.confirmDialog?.nativeElement.showModal();
  }

  confirmarAccion(): void {
    const action = this.confirmState?.action;
    this.cerrarConfirmacion();
    action?.();
  }

  cerrarConfirmacion(): void {
    this.confirmDialog?.nativeElement.close();
    this.confirmState = null;
  }

  private showMessage(type: 'success' | 'error' | 'info', text: string): void {
    this.uiMessage = { type, text };
    this.cdr.markForCheck();
  }
}
