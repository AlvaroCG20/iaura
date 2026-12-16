import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  ActividadDetalleAdmin, ActividadEnvio, ActividadFilaAdmin, CategoriaInteresAdmin, PerfilInteresAdmin, ResultadoImportarPerfiles, ResultadoPlantillaIntereses, SalaDetalleAdmin, SalaFilaAdmin, SalaNueva,
  AuditoriaAdmin, EjeAdmin, OAAdmin, OANuevo, PreguntaDetalleAdmin, PreguntaEnvio, PreguntaFilaAdmin, CursoAdmin, CursoDetalle, CursoNuevo, FiltrosUsuarios, ResultadoImportacion, ResultadoMatricula, ResultadoPapel, ResultadoPlantillaEstudiantes, AnalisisMotivacion, InstrumentoMotivacion, ResultadoMotivacion,
  FiltrosIngresos, IngresosAdmin, ResumenAdmin, UsuarioActualizacion, UsuarioAdmin, UsuarioNuevo,
} from '../models/admin.model';

const API = `${environment.apiUrl}/admin`;

/** Llamadas del panel de administración (el servidor las rechaza si la persona no es administradora). */
@Injectable({ providedIn: 'root' })
export class AdminService {
  private readonly http = inject(HttpClient);

  resumen(): Observable<ResumenAdmin> {
    return this.http.get<ResumenAdmin>(`${API}/resumen`);
  }

  ingresos(f: FiltrosIngresos): Observable<IngresosAdmin> {
    return this.http.get<IngresosAdmin>(`${API}/ingresos`, { params: { dias: f.dias, canal: f.canal, rol: f.rol, q: f.q } });
  }

  auditoria(limite = 50): Observable<AuditoriaAdmin[]> {
    return this.http.get<AuditoriaAdmin[]>(`${API}/auditoria`, { params: { limite } });
  }

  // ---- usuarios
  usuarios(filtros: FiltrosUsuarios = {}): Observable<UsuarioAdmin[]> {
    let params = new HttpParams().set('limite', 500);
    if (filtros.q) params = params.set('q', filtros.q);
    if (filtros.rol) params = params.set('rol', filtros.rol);
    if (filtros.activo !== undefined) params = params.set('activo', filtros.activo);
    if (filtros.id_curso_anio) params = params.set('id_curso_anio', filtros.id_curso_anio);
    return this.http.get<UsuarioAdmin[]>(`${API}/usuarios`, { params });
  }

  crearUsuario(datos: UsuarioNuevo): Observable<{ usuario: UsuarioAdmin; clave: string }> {
    return this.http.post<{ usuario: UsuarioAdmin; clave: string }>(`${API}/usuarios`, datos);
  }

  importarUsuarios(texto: string, rol: 'Docente' | 'Alumno', idCursoAnio: number | null): Observable<ResultadoImportacion> {
    return this.http.post<ResultadoImportacion>(`${API}/usuarios/importar`, { texto, rol, id_curso_anio: idCursoAnio });
  }

  /** Plantilla CSV de estudiantes (número, nombre y curso). */
  plantillaEstudiantes(): Observable<Blob> {
    return this.http.get(`${API}/usuarios/plantilla`, { responseType: 'blob' });
  }

  /** CSV con los estudiantes del curso y una columna por pregunta (solo salas del grupo Papel). */
  plantillaPapel(idSesion: number): Observable<Blob> {
    return this.http.get(`${API}/salas/${idSesion}/papel/plantilla`, { responseType: 'blob' });
  }

  /** CSV de un cuestionario de motivación: MMQ por curso, KIM por sala. */
  plantillaMotivacion(instrumento: InstrumentoMotivacion, id: number): Observable<Blob> {
    const params = new HttpParams().set(instrumento === 'MMQ' ? 'id_curso_anio' : 'id_sesion', id);
    return this.http.get(`${API}/motivacion/${instrumento}/plantilla`, { params, responseType: 'blob' });
  }

  importarMotivacion(instrumento: InstrumentoMotivacion, id: number, texto: string, aplicar: boolean): Observable<ResultadoMotivacion> {
    const ref = instrumento === 'MMQ' ? { id_curso_anio: id } : { id_sesion: id };
    return this.http.post<ResultadoMotivacion>(`${API}/motivacion/${instrumento}/importar`, { texto, aplicar, ...ref });
  }

  resultadosMotivacion(salasPapel: number[], salasJuego: number[]): Observable<AnalisisMotivacion> {
    const params = new HttpParams().set('salas_papel', salasPapel.join(',')).set('salas_juego', salasJuego.join(','));
    return this.http.get<AnalisisMotivacion>(`${API}/motivacion/resultados`, { params });
  }

  exportarMotivacion(salasPapel: number[], salasJuego: number[], conNumero: boolean): Observable<Blob> {
    const params = new HttpParams().set('salas_papel', salasPapel.join(',')).set('salas_juego', salasJuego.join(',')).set('con_numero', conNumero);
    return this.http.get(`${API}/motivacion/exportar`, { params, responseType: 'blob' });
  }

  importarPapel(idSesion: number, texto: string, aplicar: boolean): Observable<ResultadoPapel> {
    return this.http.post<ResultadoPapel>(`${API}/salas/${idSesion}/papel/importar`, { texto, aplicar });
  }

  importarPlantillaEstudiantes(texto: string, aplicar: boolean, idCursoAnio: number | null): Observable<ResultadoPlantillaEstudiantes> {
    return this.http.post<ResultadoPlantillaEstudiantes>(`${API}/usuarios/importar-plantilla`, { texto, aplicar, id_curso_anio: idCursoAnio });
  }

  actualizarUsuario(id: number, cambios: UsuarioActualizacion): Observable<UsuarioAdmin> {
    return this.http.patch<UsuarioAdmin>(`${API}/usuarios/${id}`, cambios);
  }

  cambiarClave(id: number, clave: string | null = null): Observable<{ clave: string }> {
    return this.http.post<{ clave: string }>(`${API}/usuarios/${id}/clave`, { clave });
  }

  // ---- cursos
  cursos(): Observable<CursoAdmin[]> {
    return this.http.get<CursoAdmin[]>(`${API}/cursos`);
  }

  curso(id: number): Observable<CursoDetalle> {
    return this.http.get<CursoDetalle>(`${API}/cursos/${id}`);
  }

  crearCurso(datos: CursoNuevo): Observable<CursoDetalle> {
    return this.http.post<CursoDetalle>(`${API}/cursos`, datos);
  }

  matricular(idCurso: number, numeros: string[]): Observable<ResultadoMatricula> {
    return this.http.post<ResultadoMatricula>(`${API}/cursos/${idCurso}/matriculas`, { numeros });
  }

  desmatricular(idCurso: number, idUsuario: number): Observable<void> {
    return this.http.delete<void>(`${API}/cursos/${idCurso}/matriculas/${idUsuario}`);
  }

  asignarDocente(idCurso: number, idUsuario: number): Observable<CursoDetalle> {
    return this.http.post<CursoDetalle>(`${API}/cursos/${idCurso}/docentes`, { id_usuario: idUsuario });
  }

  quitarDocente(idCurso: number, idUsuario: number): Observable<CursoDetalle> {
    return this.http.delete<CursoDetalle>(`${API}/cursos/${idCurso}/docentes/${idUsuario}`);
  }

  // ---- preguntas
  preguntas(filtros: { q?: string; id_oa?: number; activa?: boolean } = {}): Observable<PreguntaFilaAdmin[]> {
    let params = new HttpParams().set('limite', 500);
    if (filtros.q) params = params.set('q', filtros.q);
    if (filtros.id_oa) params = params.set('id_oa', filtros.id_oa);
    if (filtros.activa !== undefined) params = params.set('activa', filtros.activa);
    return this.http.get<PreguntaFilaAdmin[]>(`${API}/preguntas`, { params });
  }

  pregunta(id: number): Observable<PreguntaDetalleAdmin> {
    return this.http.get<PreguntaDetalleAdmin>(`${API}/preguntas/${id}`);
  }

  crearPregunta(datos: PreguntaEnvio): Observable<PreguntaDetalleAdmin> {
    return this.http.post<PreguntaDetalleAdmin>(`${API}/preguntas`, datos);
  }

  guardarPregunta(id: number, datos: Partial<PreguntaEnvio>): Observable<PreguntaDetalleAdmin> {
    return this.http.put<PreguntaDetalleAdmin>(`${API}/preguntas/${id}`, datos);
  }

  duplicarPregunta(id: number): Observable<PreguntaDetalleAdmin> {
    return this.http.post<PreguntaDetalleAdmin>(`${API}/preguntas/${id}/duplicar`, {});
  }

  eliminarPregunta(id: number): Observable<void> {
    return this.http.delete<void>(`${API}/preguntas/${id}`);
  }

  // ---- OA y ejes
  oas(): Observable<OAAdmin[]> { return this.http.get<OAAdmin[]>(`${API}/oas`); }
  crearOA(datos: OANuevo): Observable<OAAdmin[]> { return this.http.post<OAAdmin[]>(`${API}/oas`, datos); }
  actualizarOA(id: number, cambios: Partial<OANuevo>): Observable<OAAdmin[]> { return this.http.patch<OAAdmin[]>(`${API}/oas/${id}`, cambios); }
  eliminarOA(id: number): Observable<OAAdmin[]> { return this.http.delete<OAAdmin[]>(`${API}/oas/${id}`); }
  ejes(): Observable<EjeAdmin[]> { return this.http.get<EjeAdmin[]>(`${API}/ejes`); }
  crearEje(nombre: string): Observable<EjeAdmin[]> { return this.http.post<EjeAdmin[]>(`${API}/ejes`, { nombre }); }
  actualizarEje(id: number, nombre: string): Observable<EjeAdmin[]> { return this.http.patch<EjeAdmin[]>(`${API}/ejes/${id}`, { nombre }); }
  eliminarEje(id: number): Observable<EjeAdmin[]> { return this.http.delete<EjeAdmin[]>(`${API}/ejes/${id}`); }

  // ---- actividades
  actividades(): Observable<ActividadFilaAdmin[]> { return this.http.get<ActividadFilaAdmin[]>(`${API}/actividades`); }
  actividad(id: number): Observable<ActividadDetalleAdmin> { return this.http.get<ActividadDetalleAdmin>(`${API}/actividades/${id}`); }
  crearActividad(datos: ActividadEnvio): Observable<ActividadDetalleAdmin> { return this.http.post<ActividadDetalleAdmin>(`${API}/actividades`, datos); }
  guardarActividad(id: number, datos: Partial<ActividadEnvio>): Observable<ActividadDetalleAdmin> { return this.http.put<ActividadDetalleAdmin>(`${API}/actividades/${id}`, datos); }
  duplicarActividad(id: number): Observable<ActividadDetalleAdmin> { return this.http.post<ActividadDetalleAdmin>(`${API}/actividades/${id}/duplicar`, {}); }
  eliminarActividad(id: number): Observable<void> { return this.http.delete<void>(`${API}/actividades/${id}`); }

  // ---- salas
  salas(): Observable<SalaFilaAdmin[]> { return this.http.get<SalaFilaAdmin[]>(`${API}/salas`); }
  sala(id: number): Observable<SalaDetalleAdmin> { return this.http.get<SalaDetalleAdmin>(`${API}/salas/${id}`); }
  crearSala(datos: SalaNueva): Observable<SalaDetalleAdmin> { return this.http.post<SalaDetalleAdmin>(`${API}/salas`, datos); }
  actualizarSala(id: number, cambios: { inicio?: string; fin?: string; grupo_exp?: string | null; id_docente?: number }): Observable<SalaDetalleAdmin> {
    return this.http.patch<SalaDetalleAdmin>(`${API}/salas/${id}`, cambios);
  }
  /** `ids` vacío = la ven todos los docentes del curso; si no, solo los elegidos. */
  cambiarAccesoSala(id: number, ids: number[]): Observable<SalaDetalleAdmin> { return this.http.put<SalaDetalleAdmin>(`${API}/salas/${id}/acceso`, { ids_docentes: ids }); }
  extenderSala(id: number, horas: number): Observable<SalaDetalleAdmin> { return this.http.post<SalaDetalleAdmin>(`${API}/salas/${id}/extender`, { horas }); }
  cerrarSala(id: number): Observable<SalaDetalleAdmin> { return this.http.post<SalaDetalleAdmin>(`${API}/salas/${id}/cerrar`, {}); }
  reiniciarParticipacion(idSala: number, idUsuario: number): Observable<SalaDetalleAdmin> { return this.http.delete<SalaDetalleAdmin>(`${API}/salas/${idSala}/participantes/${idUsuario}`); }
  eliminarSala(id: number): Observable<void> { return this.http.delete<void>(`${API}/salas/${id}`); }

  // ---- intereses
  intereses(): Observable<CategoriaInteresAdmin[]> { return this.http.get<CategoriaInteresAdmin[]>(`${API}/intereses`); }
  crearGusto(idCategoria: number, nombre: string): Observable<CategoriaInteresAdmin[]> { return this.http.post<CategoriaInteresAdmin[]>(`${API}/intereses/categorias/${idCategoria}/detalles`, { nombre_detalle: nombre }); }
  eliminarGusto(id: number): Observable<CategoriaInteresAdmin[]> { return this.http.delete<CategoriaInteresAdmin[]>(`${API}/intereses/detalles/${id}`); }
  perfilUsuario(id: number): Observable<PerfilInteresAdmin[]> { return this.http.get<PerfilInteresAdmin[]>(`${API}/usuarios/${id}/intereses`); }
  guardarPerfil(id: number, categorias: PerfilInteresAdmin[]): Observable<PerfilInteresAdmin[]> {
    return this.http.put<PerfilInteresAdmin[]>(`${API}/usuarios/${id}/intereses`, { categorias: categorias.map(c => ({ id_categoria: c.id_categoria, ids_detalle: c.ids_detalle, detalles: c.detalles ?? [] })) });
  }
  importarPerfiles(texto: string): Observable<ResultadoImportarPerfiles> { return this.http.post<ResultadoImportarPerfiles>(`${API}/intereses/importar`, { texto }); }
  /** Plantilla CSV de intereses (con los estudiantes del curso si se indica). */
  plantillaIntereses(idCursoAnio?: number | null): Observable<Blob> {
    const params = idCursoAnio ? new HttpParams().set('id_curso_anio', idCursoAnio) : new HttpParams();
    return this.http.get(`${API}/intereses/plantilla`, { params, responseType: 'blob' });
  }
  /** Con `aplicar=false` solo muestra qué pasaría; con `true` guarda. */
  importarPlantillaIntereses(texto: string, aplicar: boolean): Observable<ResultadoPlantillaIntereses> {
    return this.http.post<ResultadoPlantillaIntereses>(`${API}/intereses/importar-plantilla`, { texto, aplicar });
  }
}
