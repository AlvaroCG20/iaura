# app/modules/analytics/repository.py
# Consultas y persistencia para el esquema analitica y sus fuentes en evaluacion/academico.
from __future__ import annotations

from datetime import datetime
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, selectinload

from app.modules.academico.models import Matricula
from app.modules.analytics import models as an_models
from app.modules.analytics.calculo import CatalogoActividad, EstudianteInput
from app.modules.evaluacion.models import (
    Alternativa,
    Actividad,
    ActividadPregunta,
    EjeTematico,
    IntentosPregunta,
    Participacion,
    PreguntaAlternativa,
    PreguntaEje,
    PreguntaOA,
    ResultadosPregunta,
    Sesion,
)


def get_snapshot_por_sesion(db: Session, id_sesion: int) -> an_models.SnapshotSesion | None:
    stmt = (
        select(an_models.SnapshotSesion)
        .where(an_models.SnapshotSesion.id_sesion == id_sesion)
    )
    return db.execute(stmt).scalar_one_or_none()


def get_resumen_estudiante_por_participacion(
    db: Session, id_participacion: int
) -> an_models.ResumenEstudiante | None:
    stmt = (
        select(an_models.ResumenEstudiante)
        .options(
            selectinload(an_models.ResumenEstudiante.desempenos_eje).selectinload(an_models.DesempenoEstudianteEje.eje),
            selectinload(an_models.ResumenEstudiante.desempenos_oa).selectinload(an_models.DesempenoEstudianteOA.oa),
            selectinload(an_models.ResumenEstudiante.respuestas_pregunta).selectinload(an_models.RespuestaEstudiantePregunta.pregunta),
            selectinload(an_models.ResumenEstudiante.respuestas_pregunta).selectinload(an_models.RespuestaEstudiantePregunta.alternativa_marcada),
            selectinload(an_models.ResumenEstudiante.respuestas_pregunta).selectinload(an_models.RespuestaEstudiantePregunta.alternativa_correcta),
            selectinload(an_models.ResumenEstudiante.snapshot),
        )
        .where(an_models.ResumenEstudiante.id_participacion == id_participacion)
    )
    return db.execute(stmt).scalar_one_or_none()


def get_resumen_curso_por_snapshot(
    db: Session, id_snapshot: int, incluye_no_finalizados: bool
) -> an_models.ResumenCurso | None:
    stmt = (
        select(an_models.ResumenCurso)
        .options(
            selectinload(an_models.ResumenCurso.desempenos_eje).selectinload(an_models.DesempenoCursoEje.eje),
            selectinload(an_models.ResumenCurso.desempenos_oa).selectinload(an_models.DesempenoCursoOA.oa),
            selectinload(an_models.ResumenCurso.desempenos_pregunta).selectinload(an_models.DesempenoCursoPregunta.pregunta),
            selectinload(an_models.ResumenCurso.desempenos_pregunta).selectinload(an_models.DesempenoCursoPregunta.distractor_mas_frecuente),
            selectinload(an_models.ResumenCurso.snapshot),
        )
        .where(
            an_models.ResumenCurso.id_snapshot == id_snapshot,
            an_models.ResumenCurso.incluye_no_finalizados == incluye_no_finalizados,
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def cargar_catalogo_actividad(db: Session, id_actividad: int) -> CatalogoActividad:
    # 1. Preguntas de la actividad en orden
    stmt_p = (
        select(ActividadPregunta.id_pregunta)
        .where(ActividadPregunta.id_actividad == id_actividad)
        .order_by(ActividadPregunta.orden)
    )
    ids_preguntas = list(db.execute(stmt_p).scalars().all())

    # 2. Alternativas correctas
    stmt_corr = (
        select(PreguntaAlternativa.id_pregunta, PreguntaAlternativa.id_alternativa)
        .where(
            PreguntaAlternativa.id_pregunta.in_(ids_preguntas) if ids_preguntas else False,
            PreguntaAlternativa.es_correcta == True,
        )
    )
    alternativas_correctas = dict(db.execute(stmt_corr).all()) if ids_preguntas else {}

    # 3. Pregunta -> Ejes (normalizados a su eje temático canónico sin importar nivel)
    # Obtenemos el id_canonico (mínimo id_eje por nombre de eje, ej: 1 para "Números", 2 para "Álgebra y Funciones")
    stmt_ejes = (
        select(PreguntaEje.id_pregunta, EjeTematico.nombre)
        .join(EjeTematico, PreguntaEje.id_eje == EjeTematico.id_eje)
        .where(PreguntaEje.id_pregunta.in_(ids_preguntas) if ids_preguntas else False)
    )
    
    # Mapa de nombre normalizado a ID canónico (1: Números, 2: Álgebra, 3: Geometría, 4: Probabilidad)
    stmt_canonicos = select(EjeTematico.id_eje, EjeTematico.nombre).order_by(EjeTematico.id_eje)
    mapa_canonico: dict[str, int] = {}
    for id_e, nom in db.execute(stmt_canonicos).all():
        n_norm = nom.strip().lower()
        if n_norm not in mapa_canonico:
            mapa_canonico[n_norm] = id_e

    pregunta_ejes: dict[int, list[int]] = {}
    if ids_preguntas:
        for id_p, nom_eje in db.execute(stmt_ejes).all():
            id_can = mapa_canonico.get(nom_eje.strip().lower())
            if id_can:
                if id_can not in pregunta_ejes.setdefault(id_p, []):
                    pregunta_ejes[id_p].append(id_can)


    # 4. Pregunta -> OAs
    stmt_oas = (
        select(PreguntaOA.id_pregunta, PreguntaOA.id_oa)
        .where(PreguntaOA.id_pregunta.in_(ids_preguntas) if ids_preguntas else False)
    )
    pregunta_oas: dict[int, list[int]] = {}
    if ids_preguntas:
        for id_p, id_o in db.execute(stmt_oas).all():
            pregunta_oas.setdefault(id_p, []).append(id_o)

    return CatalogoActividad(
        id_actividad=id_actividad,
        ids_preguntas=ids_preguntas,
        alternativas_correctas=alternativas_correctas,
        pregunta_ejes=pregunta_ejes,
        pregunta_oas=pregunta_oas,
    )


def cargar_estudiantes_sesion(db: Session, id_sesion: int) -> list[EstudianteInput]:
    # 1. Participaciones de la sesión
    stmt_part = select(Participacion).where(Participacion.id_sesion == id_sesion)
    participaciones = list(db.execute(stmt_part).scalars().all())
    if not participaciones:
        return []

    p_ids = [p.id_participacion for p in participaciones]

    # 2. Resultados consolidados
    stmt_res = select(ResultadosPregunta).where(ResultadosPregunta.id_participacion.in_(p_ids))
    resultados = list(db.execute(stmt_res).scalars().all())

    # 3. Métricas de telemetría desde intentos_pregunta. Un evento = una visita a la pregunta:
    #    id_alternativa_seleccionada IS NULL = 'Pregunta_Abierta' (se cerró sin responder); si no, 'Intento_Respuesta'.
    #    «aperturas» (visitas) = ambos tipos; «intentos_respuesta» = solo los que terminaron respondiendo.
    stmt_aperturas = (
        select(
            IntentosPregunta.id_participacion,
            IntentosPregunta.id_pregunta,
            func.count().label("total"),
        )
        .where(
            IntentosPregunta.id_participacion.in_(p_ids),
            IntentosPregunta.id_alternativa_seleccionada.is_(None),
        )
        .group_by(IntentosPregunta.id_participacion, IntentosPregunta.id_pregunta)
    )
    aperturas_dict: dict[tuple[int, int], int] = {
        (row[0], row[1]): row[2] for row in db.execute(stmt_aperturas).all()
    }

    stmt_intentos = (
        select(
            IntentosPregunta.id_participacion,
            IntentosPregunta.id_pregunta,
            func.count().label("total"),
        )
        .where(
            IntentosPregunta.id_participacion.in_(p_ids),
            IntentosPregunta.id_alternativa_seleccionada.isnot(None),
        )
        .group_by(IntentosPregunta.id_participacion, IntentosPregunta.id_pregunta)
    )
    intentos_dict: dict[tuple[int, int], int] = {
        (row[0], row[1]): row[2] for row in db.execute(stmt_intentos).all()
    }

    # Armar mapa de respuestas por participación
    mapa_respuestas: dict[int, dict[int, dict]] = {p.id_participacion: {} for p in participaciones}
    for r in resultados:
        clave = (r.id_participacion, r.id_pregunta)
        mapa_respuestas[r.id_participacion][r.id_pregunta] = {
            "estado": r.estado,
            "id_alternativa_marcada": r.id_alternativa_final,
            "aperturas": aperturas_dict.get(clave, 0) + intentos_dict.get(clave, 0),   # visitas = sin responder + con respuesta
            "intentos_respuesta": intentos_dict.get(clave, 0),
        }

    estudiantes = []
    for p in participaciones:
        finalizo = p.fecha_fin is not None
        estudiantes.append(
            EstudianteInput(
                id_participacion=p.id_participacion,
                id_usuario=p.id_usuario,
                finalizo=finalizo,
                tiempo_total_seg=p.tiempo_demorado_total_segundos,
                respuestas=mapa_respuestas.get(p.id_participacion, {}),
            )
        )
    return estudiantes


def contar_matriculados_curso(db: Session, id_curso_anio: int) -> int:
    from app.modules.auth.models import Usuario, Rol
    from app.modules.auth.repository import ROL_ALUMNO

    stmt = (
        select(func.count(Matricula.id_matricula))
        .join(Usuario, Matricula.id_usuario == Usuario.id_usuario)
        .join(Rol, Usuario.id_rol == Rol.id_rol)
        .where(
            Matricula.id_curso_anio == id_curso_anio,
            Matricula.activa == True,
            Rol.nombre == ROL_ALUMNO,
        )
    )
    return db.execute(stmt).scalar() or 0



def listar_sesiones_vencidas_sin_snapshot(db: Session, margen_segundos: int = 120) -> list[Sesion]:
    """
    Busca sesiones cuya fecha_fin + margen ya pasó, pero aún no tienen snapshot calculado.
    """
    ahora = datetime.utcnow()
    stmt = (
        select(Sesion)
        .outerjoin(an_models.SnapshotSesion, Sesion.id_sesion == an_models.SnapshotSesion.id_sesion)
        .where(
            an_models.SnapshotSesion.id_snapshot.is_(None),
            Sesion.fecha_fin.isnot(None),
            text(f"evaluacion.sesiones.fecha_fin + interval '{margen_segundos} seconds' <= :ahora"),
        )
        .params(ahora=ahora)
    )
    return list(db.execute(stmt).scalars().all())


def get_participacion_sesion_estudiante(
    db: Session, id_sesion: int, id_usuario: int
) -> Participacion | None:
    stmt = select(Participacion).where(
        Participacion.id_sesion == id_sesion,
        Participacion.id_usuario == id_usuario,
    )
    return db.execute(stmt).scalar_one_or_none()


def pregunta_pertenece_a_actividad(
    db: Session, id_actividad: int | None, id_pregunta: int
) -> bool:
    if id_actividad is None:
        return False
    stmt = select(ActividadPregunta.id_pregunta).where(
        ActividadPregunta.id_actividad == id_actividad,
        ActividadPregunta.id_pregunta == id_pregunta,
    )
    return db.execute(stmt).scalar_one_or_none() is not None


def listar_eventos_interaccion(
    db: Session, id_participacion: int, id_pregunta: int
) -> list[IntentosPregunta]:
    stmt = (
        select(IntentosPregunta)
        .where(
            IntentosPregunta.id_participacion == id_participacion,
            IntentosPregunta.id_pregunta == id_pregunta,
        )
        .order_by(
            IntentosPregunta.fecha_registro.asc().nulls_last(),
            IntentosPregunta.ocurrio_al_segundo.asc().nulls_last(),
            IntentosPregunta.intento_nro_por_pregunta.asc().nulls_last(),
            IntentosPregunta.id_intento.asc(),
        )
    )
    return list(db.execute(stmt).scalars().all())


def get_resultado_pregunta(
    db: Session, id_participacion: int, id_pregunta: int
) -> ResultadosPregunta | None:
    stmt = select(ResultadosPregunta).where(
        ResultadosPregunta.id_participacion == id_participacion,
        ResultadosPregunta.id_pregunta == id_pregunta,
    )
    return db.execute(stmt).scalar_one_or_none()


def cargar_alternativas_pregunta(
    db: Session, id_pregunta: int
) -> tuple[dict[int, str], set[int]]:
    stmt = (
        select(
            PreguntaAlternativa.id_alternativa,
            Alternativa.texto,
            PreguntaAlternativa.es_correcta,
        )
        .join(Alternativa, Alternativa.id_alternativa == PreguntaAlternativa.id_alternativa)
        .where(PreguntaAlternativa.id_pregunta == id_pregunta)
    )
    filas = db.execute(stmt).all()
    textos = {id_alternativa: texto for id_alternativa, texto, _ in filas}
    correctas = {id_alternativa for id_alternativa, _, es_correcta in filas if es_correcta}
    return textos, correctas
