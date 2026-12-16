# app/modules/docente/router.py
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.academico.models import Curso, CursoAnio, DocenteCurso, Matricula
from app.modules.analytics import models as an_models
from app.modules.analytics.calculo import clasificar_nivel_logro
from app.modules.analytics.exploracion import explorar_curriculo
from app.modules.analytics.service import MARGEN_LATENCIA_SEGUNDOS, es_sesion_cerrada
from app.modules.auth.models import Rol, Usuario
from app.modules.auth.repository import ROL_ALUMNO
from app.modules.docente.acceso import exigir_visible, visible_para
from app.modules.docente.dashboard import anio_vigente, distribucion_de_logro, promedio_ponderado
from app.modules.docente.repository import get_alumnos_curso, get_cursos_docente
from app.modules.docente.schemas import (
    ActividadEstudianteOut,
    AlumnoEnCursoOut,
    AlumnoSesionItemOut,
    CursoOut,
    DocenteDashboardResumenOut,
    EstudianteRevisarOut,
    FocoActividadOut,
    OAReforzarOut,
    PreguntaActividadOut,
    SesionResumenDocenteOut,
)
from app.modules.evaluacion.models import Actividad, Participacion, Sesion
from app.shared.dependencies import get_current_user, get_db

router = APIRouter()

ROL_DOCENTE = "Docente"


def _require_docente(current_user=Depends(get_current_user)):
    """Verifica que el usuario autenticado tenga rol Docente."""
    if not current_user.rol or current_user.rol.nombre != ROL_DOCENTE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso permitido solo para docentes.",
        )
    return current_user


def _validar_pertenencia_curso(db: Session, id_docente: int, id_curso_anio: int):
    asignado = (
        db.query(DocenteCurso)
        .filter(
            DocenteCurso.id_usuario == id_docente,
            DocenteCurso.id_curso_anio == id_curso_anio,
        )
        .first()
    )
    if not asignado:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos sobre este curso.",
        )


@router.get("/cursos", response_model=list[CursoOut])
def mis_cursos(
    db: Session = Depends(get_db),
    current_user=Depends(_require_docente),
):
    """
    Devuelve los cursos asignados al docente autenticado,
    con el total de alumnos matriculados activos en cada uno.
    """
    return get_cursos_docente(db, current_user.id_usuario)


@router.get("/cursos/{id_curso_anio}/alumnos", response_model=list[AlumnoEnCursoOut])
def alumnos_del_curso(
    id_curso_anio: int,
    db: Session = Depends(get_db),
    current_user=Depends(_require_docente),
):
    """
    Devuelve los alumnos con matrícula activa en el curso-año indicado.
    Solo accesible por el docente asignado.
    """
    _validar_pertenencia_curso(db, current_user.id_usuario, id_curso_anio)
    return get_alumnos_curso(db, id_curso_anio)


@router.get("/cursos/{id_curso_anio}/sesiones", response_model=list[SesionResumenDocenteOut])
def sesiones_del_curso(
    id_curso_anio: int,
    db: Session = Depends(get_db),
    current_user=Depends(_require_docente),
):
    """
    Devuelve todas las sesiones de evaluación creadas para un curso específico,
    con sus estados (Programada, En_Curso, Cerrada, Calculando) y resúmenes de analítica.
    """
    _validar_pertenencia_curso(db, current_user.id_usuario, id_curso_anio)

    stmt = (
        select(
            Sesion.id_sesion,
            Sesion.codigo_sesion,
            Sesion.id_actividad,
            Actividad.nombre.label("nombre_actividad"),
            Sesion.id_curso_anio,
            Curso.curso.label("nombre_curso"),
            Sesion.fecha_inicio,
            Sesion.fecha_fin,
            an_models.SnapshotSesion.id_snapshot,
        )
        .join(Actividad, Sesion.id_actividad == Actividad.id_actividad)
        .join(CursoAnio, Sesion.id_curso_anio == CursoAnio.id_curso_anio)
        .join(Curso, CursoAnio.id_curso == Curso.id_curso)
        .outerjoin(an_models.SnapshotSesion, Sesion.id_sesion == an_models.SnapshotSesion.id_sesion)
        .where(Sesion.id_curso_anio == id_curso_anio, visible_para(current_user.id_usuario))
        .order_by(Sesion.fecha_inicio.desc())
    )
    rows = db.execute(stmt).mappings().all()

    ahora = datetime.utcnow()
    resultado = []
    for r in rows:
        id_s = r["id_sesion"]
        id_snap = r["id_snapshot"]
        s_fin = r["fecha_fin"]
        s_ini = r["fecha_inicio"]

        # Determinar estado: programada (aún no empieza), en curso (dentro de su ventana), cerrada o calculando
        if s_ini and ahora < s_ini:
            estado = "Programada"
        elif s_fin and ahora < s_fin:
            estado = "En_Curso"
        elif id_snap is not None:
            estado = "Cerrada"
        else:
            estado = "Calculando"

        # Conteo de participaciones
        stmt_parts = select(
            func.count(Participacion.id_participacion).label("ingresaron"),
            func.count(Participacion.fecha_fin).label("finalizaron"),
        ).where(Participacion.id_sesion == id_s)
        p_row = db.execute(stmt_parts).one()
        ingresaron = p_row[0] or 0
        finalizaron = p_row[1] or 0
        if estado not in ("En_Curso", "Programada"):
            # Con la sesión cerrada, quien no envió la actividad se cuenta como quien nunca ingresó.
            ingresaron = finalizaron

        # Conteo de matriculados
        stmt_mat = (
            select(func.count(Matricula.id_matricula))
            .join(Usuario, Matricula.id_usuario == Usuario.id_usuario)
            .join(Rol, Usuario.id_rol == Rol.id_rol)
            .where(
                Matricula.id_curso_anio == id_curso_anio,
                Matricula.activa.is_(True),
                Rol.nombre == ROL_ALUMNO,
            )
        )
        matriculados = db.execute(stmt_mat).scalar() or 0

        # Si tiene snapshot y la sesión ya está cerrada, traer promedios SÍ / NO
        prom_si = None
        prom_no = None
        if id_snap and estado == "Cerrada":
            rc_si = (
                db.query(an_models.ResumenCurso)
                .filter(an_models.ResumenCurso.id_snapshot == id_snap, an_models.ResumenCurso.incluye_no_finalizados == True)
                .first()
            )
            rc_no = (
                db.query(an_models.ResumenCurso)
                .filter(an_models.ResumenCurso.id_snapshot == id_snap, an_models.ResumenCurso.incluye_no_finalizados == False)
                .first()
            )
            prom_si = rc_si.promedio_porcentaje_logro if rc_si else None
            prom_no = rc_no.promedio_porcentaje_logro if rc_no else None


        resultado.append(
            SesionResumenDocenteOut(
                id_sesion=id_s,
                codigo_sesion=r["codigo_sesion"],
                id_actividad=r["id_actividad"],
                nombre_actividad=r["nombre_actividad"],
                id_curso_anio=r["id_curso_anio"],
                nombre_curso=r["nombre_curso"],
                fecha_inicio=r["fecha_inicio"],
                fecha_fin=s_fin,
                estado_sesion=estado,
                total_matriculados=matriculados,
                total_ingresaron=ingresaron,
                total_finalizaron=finalizaron,
                promedio_logro_si=prom_si,
                promedio_logro_no=prom_no,
                tiene_snapshot=id_snap is not None,
            )
        )
    return resultado


@router.get("/sesiones/{id_sesion}/preguntas", response_model=list[PreguntaActividadOut])
def preguntas_de_la_sesion(id_sesion: int, db: Session = Depends(get_db), current_user=Depends(_require_docente)):
    """Las preguntas de la actividad de una sala, en orden y con su alternativa correcta (para el docente, también antes de abrirla)."""
    from app.modules.admin.servicio_preguntas import pregunta_a_dict
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status_code=404, detail="Sesión no encontrada.")
    _validar_pertenencia_curso(db, current_user.id_usuario, sesion.id_curso_anio)
    exigir_visible(db, current_user.id_usuario, sesion)
    actividad = db.get(Actividad, sesion.id_actividad) if sesion.id_actividad else None
    if not actividad:
        return []
    salida = []
    for ap in sorted(actividad.preguntas_asociadas, key=lambda x: x.orden):
        d = pregunta_a_dict(db, ap.pregunta)
        salida.append({"numero": ap.orden, "id_pregunta": ap.id_pregunta, "enunciado": d["enunciado"],
                       "objetivos": [f"{o['codigo']} · {o['nivel']}" if o.get("nivel") else o["codigo"] for o in d["oa_ref"]],
                       "alternativas": [{"orden": a["orden"], "texto": a["texto"], "es_correcta": a["es_correcta"]} for a in d["alternativas"]]})
    return salida


@router.get("/sesiones/{id_sesion}/alumnos", response_model=list[AlumnoSesionItemOut])
def lista_alumnos_sesion(
    id_sesion: int,
    db: Session = Depends(get_db),
    current_user=Depends(_require_docente),
):
    """
    Retorna la lista de todos los estudiantes de la sesión con su desempeño individual
    (para la pestaña de alumnos en la vista de analítica del docente).
    """
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status_code=404, detail="Sesión no encontrada.")
    _validar_pertenencia_curso(db, current_user.id_usuario, sesion.id_curso_anio)
    exigir_visible(db, current_user.id_usuario, sesion)

    # Buscar resúmenes de analitica si existen
    snap = (
        db.query(an_models.SnapshotSesion)
        .filter(an_models.SnapshotSesion.id_sesion == id_sesion)
        .first()
    )

    stmt = (
        select(
            Usuario.id_usuario,
            Usuario.nombre_usuario,
            Usuario.numero_estudiante,
            Participacion.id_participacion,
            Participacion.fecha_fin,
            Participacion.tiempo_demorado_total_segundos,
            Participacion.puntaje_final,
            Participacion.total_preguntas_actividad,
            an_models.ResumenEstudiante.puntaje,
            an_models.ResumenEstudiante.porcentaje_logro,
            an_models.ResumenEstudiante.elegible_modo_no,
        )
        .join(Matricula, Matricula.id_usuario == Usuario.id_usuario)
        .join(Rol, Usuario.id_rol == Rol.id_rol)
        .outerjoin(
            Participacion,
            (Participacion.id_usuario == Usuario.id_usuario) & (Participacion.id_sesion == id_sesion),
        )
        .outerjoin(
            an_models.ResumenEstudiante,
            an_models.ResumenEstudiante.id_participacion == Participacion.id_participacion,
        )
        .where(
            Matricula.id_curso_anio == sesion.id_curso_anio,
            Matricula.activa.is_(True),
            Rol.nombre == ROL_ALUMNO,
        )
        .order_by(Usuario.nombre_usuario)
    )
    rows = db.execute(stmt).mappings().all()

    alumnos = []
    for r in rows:
        finalizo = r["fecha_fin"] is not None
        pct = None  # sin envío no hay desempeño que atribuir
        if finalizo:
            pct = r["porcentaje_logro"] if r["porcentaje_logro"] is not None else (r["puntaje_final"] if r["puntaje_final"] is not None else 0.0)
        alumnos.append(
            AlumnoSesionItemOut(
                id_usuario=r["id_usuario"],
                nombre_usuario=r["nombre_usuario"],
                numero_estudiante=r["numero_estudiante"],
                id_participacion=r["id_participacion"],
                finalizo=finalizo,
                fecha_fin=r["fecha_fin"],
                tiempo_total_segundos=r["tiempo_demorado_total_segundos"],
                puntaje=r["puntaje"] if r["puntaje"] is not None else None,
                total_preguntas=r["total_preguntas_actividad"],
                porcentaje_logro=pct,
                nivel_logro=clasificar_nivel_logro(pct) if pct is not None else None,
                elegible_modo_no=bool(r["elegible_modo_no"]),
            )
        )
    return alumnos


@router.get("/estudiantes/{id_usuario}/actividades", response_model=list[ActividadEstudianteOut])
def actividades_de_estudiante(
    id_usuario: int,
    db: Session = Depends(get_db),
    current_user=Depends(_require_docente),
):
    """
    Historial de actividades de un estudiante, limitado a los cursos donde enseña el docente.
    Las sesiones aún abiertas se informan sin resultado (pendiente, no cero).
    """
    alumno = db.get(Usuario, id_usuario)
    if not alumno or not alumno.rol or alumno.rol.nombre != ROL_ALUMNO:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado.")

    filas = db.execute(
        select(Participacion, Sesion, Actividad.nombre, Curso.curso, an_models.ResumenEstudiante.porcentaje_logro)
        .join(Sesion, Participacion.id_sesion == Sesion.id_sesion)
        .join(Actividad, Sesion.id_actividad == Actividad.id_actividad)
        .join(CursoAnio, Sesion.id_curso_anio == CursoAnio.id_curso_anio)
        .join(Curso, CursoAnio.id_curso == Curso.id_curso)
        .join(
            DocenteCurso,
            (DocenteCurso.id_curso_anio == Sesion.id_curso_anio) & (DocenteCurso.id_usuario == current_user.id_usuario),
        )
        .outerjoin(an_models.ResumenEstudiante, an_models.ResumenEstudiante.id_participacion == Participacion.id_participacion)
        .where(Participacion.id_usuario == id_usuario, visible_para(current_user.id_usuario))
        .order_by(Sesion.fecha_inicio.desc())
    ).all()

    resultado = []
    for participacion, sesion, nombre_actividad, nombre_curso, logro in filas:
        disponible = es_sesion_cerrada(sesion)
        pct = logro if disponible else None
        resultado.append(
            ActividadEstudianteOut(
                id_sesion=sesion.id_sesion,
                id_participacion=participacion.id_participacion,
                nombre_actividad=nombre_actividad,
                nombre_curso=nombre_curso,
                fecha_inicio=sesion.fecha_inicio,
                finalizo=participacion.fecha_fin is not None,
                resultados_disponibles=disponible,
                porcentaje_logro=pct,
                nivel_logro=clasificar_nivel_logro(pct) if pct is not None else None,
            )
        )
    return resultado


@router.get("/resumen", response_model=DocenteDashboardResumenOut)
def dashboard_docente(
    id_curso_anio: int | None = Query(None, description="Limita el resumen a un curso; sin él, se consideran todos los cursos del año."),
    db: Session = Depends(get_db),
    current_user=Depends(_require_docente),
):
    """
    Resumen del inicio del docente: logro promedio, distribución de resultados, última actividad cerrada y
    actividades recientes, de UN curso (`id_curso_anio`) o de todos sus cursos del año vigente.

    - Los cursos activos son los del año vigente; el curso pedido puede ser de cualquier año en que el docente enseñe.
    - Solo cuentan las actividades cerradas. El logro promedio pondera por estudiantes evaluados, no promedia promedios.
    """
    todos = get_cursos_docente(db, current_user.id_usuario)
    anio = anio_vigente(todos)
    cursos = [c for c in todos if c["anio"] == anio]
    elegido = None
    if id_curso_anio is not None:
        elegido = next((c for c in todos if c["id_curso_anio"] == id_curso_anio), None)
        if elegido is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes permisos sobre este curso.")
        c_ids = [id_curso_anio]
    else:
        c_ids = [c["id_curso_anio"] for c in cursos]

    # Sesiones del alcance elegido, separando las ya cerradas de las que siguen abiertas o no han empezado.
    ahora = datetime.utcnow()
    filas_ses = db.execute(
        select(Sesion.id_sesion, Sesion.fecha_fin).where(Sesion.id_curso_anio.in_(c_ids), visible_para(current_user.id_usuario))
    ).all() if c_ids else []
    s_ids = [i for i, _ in filas_ses]
    cerradas = [i for i, fin in filas_ses if fin is not None and fin <= ahora]
    from app.modules.analytics.service import actualizar_snapshots_obsoletos
    actualizar_snapshots_obsoletos(db, s_ids)

    # Análisis de las sesiones cerradas (población «todos los que ingresaron», como el resto de la analítica).
    stmt_rc = (
        select(an_models.ResumenCurso)
        .join(an_models.SnapshotSesion, an_models.ResumenCurso.id_snapshot == an_models.SnapshotSesion.id_snapshot)
        .join(Sesion, an_models.SnapshotSesion.id_sesion == Sesion.id_sesion)
        .where(
            an_models.SnapshotSesion.id_sesion.in_(cerradas),
            an_models.ResumenCurso.incluye_no_finalizados == True,
            Sesion.fecha_fin.isnot(None),
            Sesion.fecha_fin <= ahora,
        )
    )
    resumenes_curso = list(db.execute(stmt_rc).scalars().all()) if cerradas else []
    promedio_gral, n_evaluaciones = promedio_ponderado(resumenes_curso)
    dist = distribucion_de_logro(resumenes_curso)

    # Últimas 5 sesiones del alcance elegido
    ultimas = []
    for cid in c_ids:
        ultimas.extend(sesiones_del_curso(cid, db, current_user))
    ultimas.sort(key=lambda s: s.fecha_inicio or datetime.min, reverse=True)

    return DocenteDashboardResumenOut(
        nombre_docente=current_user.nombre_usuario,
        total_cursos_activos=len(cursos),
        total_sesiones_realizadas=len(cerradas),
        total_sesiones_abiertas=len(s_ids) - len(cerradas),
        n_actividades_en_promedio=len(resumenes_curso),
        n_evaluaciones=n_evaluaciones,
        cursos_en_alcance=len(c_ids),
        curso_seleccionado=CursoOut.model_validate(elegido) if elegido is not None else None,
        promedio_logro_general=promedio_gral,
        nivel_logro_general=clasificar_nivel_logro(promedio_gral) if promedio_gral is not None else None,
        distribucion_logro=dist,
        cursos_activos=[CursoOut.model_validate(c) for c in cursos],
        ultimas_sesiones=ultimas[:5],
        foco_ultima_actividad=_foco_ultima_actividad(db, s_ids),
    )


UMBRAL_REFUERZO = 50.0
# En el inicio solo se destaca lo más urgente; la prioridad media se consulta en la actividad.
_ORDEN_PRIORIDAD = {"alta": 0, "sin_entrega": 1}


def _foco_ultima_actividad(db: Session, s_ids: list[int]) -> FocoActividadOut | None:
    """OA a reforzar y estudiantes a revisar de la última sesión cerrada con analítica calculada."""
    if not s_ids:
        return None
    fila = db.execute(
        select(an_models.SnapshotSesion, Sesion.id_sesion, Actividad.nombre, Curso.curso)
        .join(Sesion, an_models.SnapshotSesion.id_sesion == Sesion.id_sesion)
        .join(Actividad, Sesion.id_actividad == Actividad.id_actividad)
        .join(CursoAnio, Sesion.id_curso_anio == CursoAnio.id_curso_anio)
        .join(Curso, CursoAnio.id_curso == Curso.id_curso)
        .where(an_models.SnapshotSesion.id_sesion.in_(s_ids), Sesion.fecha_fin <= datetime.utcnow())
        .order_by(Sesion.fecha_fin.desc())
        .limit(1)
    ).first()
    if not fila:
        return None
    snapshot, id_sesion, nombre_actividad, nombre_curso = fila
    exploracion = explorar_curriculo(db, snapshot, True, UMBRAL_REFUERZO)
    oas = sorted(
        (o for o in exploracion["oas"] if o["logro"] is not None and o["logro"] < UMBRAL_REFUERZO),
        key=lambda o: o["logro"],
    )[:5]
    estudiantes = sorted(
        (e for e in exploracion["estudiantes"] if e["prioridad"] in _ORDEN_PRIORIDAD),
        key=lambda e: (_ORDEN_PRIORIDAD[e["prioridad"]], e["logro"]),
    )[:5]
    return FocoActividadOut(
        id_sesion=id_sesion,
        nombre_actividad=nombre_actividad,
        nombre_curso=nombre_curso,
        n_estudiantes=exploracion["n_estudiantes"],
        umbral=UMBRAL_REFUERZO,
        oas_a_reforzar=[OAReforzarOut(**{k: o[k] for k in OAReforzarOut.model_fields}) for o in oas],
        estudiantes_a_revisar=[
            EstudianteRevisarOut(**{k: e[k] for k in EstudianteRevisarOut.model_fields}) for e in estudiantes
        ],
    )
