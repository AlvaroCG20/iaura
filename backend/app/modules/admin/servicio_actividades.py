"""Actividades y salas (sesiones) para el panel de administración.

- Las horas que escribe la persona son **hora de Chile**; en la base se guardan en UTC (naive).
- Una actividad con partidas no cambia de preguntas; solo se borra lo que no tiene datos.
"""
import random
import string
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.modules.academico.models import Curso, CursoAnio, DocenteCurso, Matricula
from app.modules.analytics import repository as an_repo
from app.modules.analytics import service as an_service
from app.modules.auth.models import Rol, Usuario
from app.modules.ia.models import PerfilInteres
from app.modules.docente import acceso
from app.modules.evaluacion.models import Actividad, ActividadPregunta, Participacion, Pregunta, Sesion

CHILE = ZoneInfo("America/Santiago")
GRUPOS_EXP = ("G1", "G2", "G3", "PAPEL")  # PAPEL: prueba en papel, las respuestas se importan por CSV


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


# ================================================================= horas
def chile_a_utc(valor: datetime) -> datetime:
    """Hora escrita en Chile (sin zona) → UTC naive. Si ya trae zona, solo se convierte."""
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=CHILE)
    return valor.astimezone(timezone.utc).replace(tzinfo=None)


def utc_a_chile(valor: datetime | None) -> str | None:
    """UTC naive → «AAAA-MM-DDTHH:MM» en hora de Chile (formato de un campo datetime-local)."""
    if valor is None:
        return None
    return valor.replace(tzinfo=timezone.utc).astimezone(CHILE).strftime("%Y-%m-%dT%H:%M")


def estado_sala(s: Sesion, ahora: datetime | None = None) -> str:
    ahora = ahora or datetime.utcnow()
    if s.fecha_inicio and ahora < s.fecha_inicio:
        return "programada"
    if s.fecha_fin and ahora >= s.fecha_fin:
        return "cerrada"
    return "activa"


# ================================================================= actividades
def _fila_actividad(db: Session, a: Actividad) -> dict:
    n_preg = db.execute(select(func.count()).select_from(ActividadPregunta).where(ActividadPregunta.id_actividad == a.id_actividad)).scalar()
    n_ses = db.execute(select(func.count()).select_from(Sesion).where(Sesion.id_actividad == a.id_actividad)).scalar()
    n_part = db.execute(select(func.count()).select_from(Participacion).join(Sesion, Sesion.id_sesion == Participacion.id_sesion)
                        .where(Sesion.id_actividad == a.id_actividad)).scalar()
    return {"id_actividad": a.id_actividad, "nombre": a.nombre, "descripcion": a.descripcion, "tiempo_limite": a.tiempo_limite,
            "max_intentos": a.max_intentos, "n_preguntas": int(n_preg or 0), "n_salas": int(n_ses or 0), "n_participaciones": int(n_part or 0),
            "preguntas_bloqueadas": bool(n_part), "se_puede_borrar": not n_ses}


def listar_actividades(db: Session) -> list[dict]:
    return [_fila_actividad(db, a) for a in db.execute(select(Actividad).order_by(Actividad.id_actividad.desc())).scalars()]


def obtener_actividad(db: Session, id_actividad: int) -> Actividad:
    a = db.get(Actividad, id_actividad)
    if not a:
        raise _error(404, "No existe esa actividad.")
    return a


def detalle_actividad(db: Session, id_actividad: int) -> dict:
    a = obtener_actividad(db, id_actividad)
    d = _fila_actividad(db, a)
    filas = db.execute(select(ActividadPregunta.id_pregunta, ActividadPregunta.orden, Pregunta.enunciado)
                       .join(Pregunta, Pregunta.id_pregunta == ActividadPregunta.id_pregunta)
                       .where(ActividadPregunta.id_actividad == id_actividad).order_by(ActividadPregunta.orden)).all()
    d["preguntas"] = [{"id_pregunta": i, "orden": o, "enunciado": e} for i, o, e in filas]
    return d


def _validar_preguntas(db: Session, ids: list[int]) -> list[int]:
    if len(set(ids)) != len(ids):
        raise _error(422, "Una pregunta está repetida en la actividad.")
    if ids:
        existentes = set(db.execute(select(Pregunta.id_pregunta).where(Pregunta.id_pregunta.in_(ids))).scalars())
        if set(ids) - existentes:
            raise _error(422, f"No existen las preguntas {sorted(set(ids) - existentes)}.")
    return ids


def _poner_preguntas(db: Session, id_actividad: int, ids: list[int]) -> None:
    db.execute(text("delete from evaluacion.actividad_preguntas where id_actividad = :a"), {"a": id_actividad})
    db.flush()
    for orden, idp in enumerate(ids, start=1):
        db.add(ActividadPregunta(id_actividad=id_actividad, id_pregunta=idp, orden=orden))
    db.flush()


def crear_actividad(db: Session, datos: dict, id_docente: int | None) -> Actividad:
    nombre = (datos.get("nombre") or "").strip()
    if not nombre:
        raise _error(422, "La actividad necesita un nombre.")
    ids = _validar_preguntas(db, datos.get("ids_preguntas") or [])
    a = Actividad(nombre=nombre, descripcion=datos.get("descripcion"), tiempo_limite=datos.get("tiempo_limite"),
                  max_intentos=datos.get("max_intentos"), creada_por=id_docente)
    db.add(a)
    db.flush()
    _poner_preguntas(db, a.id_actividad, ids)
    return a


def actualizar_actividad(db: Session, id_actividad: int, datos: dict) -> dict:
    a = obtener_actividad(db, id_actividad)
    cambios: dict = {}
    for campo in ("nombre", "descripcion", "tiempo_limite", "max_intentos"):
        if campo in datos and getattr(a, campo) != datos[campo]:
            if campo == "nombre" and not (datos[campo] or "").strip():
                raise _error(422, "El nombre no puede quedar vacío.")
            setattr(a, campo, datos[campo].strip() if campo == "nombre" else datos[campo])
            cambios[campo] = True
    if datos.get("ids_preguntas") is not None:
        ids = _validar_preguntas(db, datos["ids_preguntas"])
        actuales = list(db.execute(select(ActividadPregunta.id_pregunta).where(ActividadPregunta.id_actividad == id_actividad)
                                   .order_by(ActividadPregunta.orden)).scalars())
        if ids != actuales:
            if _fila_actividad(db, a)["preguntas_bloqueadas"]:
                raise _error(409, "Esta actividad ya tiene partidas: no se pueden cambiar sus preguntas. Usa «Duplicar» para hacer una nueva.")
            _poner_preguntas(db, id_actividad, ids)
            cambios["preguntas"] = True
    db.flush()
    return cambios


def duplicar_actividad(db: Session, id_actividad: int, id_docente: int | None) -> Actividad:
    a = obtener_actividad(db, id_actividad)
    ids = list(db.execute(select(ActividadPregunta.id_pregunta).where(ActividadPregunta.id_actividad == id_actividad)
                          .order_by(ActividadPregunta.orden)).scalars())
    return crear_actividad(db, {"nombre": f"{a.nombre} (copia)", "descripcion": a.descripcion, "tiempo_limite": a.tiempo_limite,
                                "max_intentos": a.max_intentos, "ids_preguntas": ids}, id_docente)


def eliminar_actividad(db: Session, id_actividad: int) -> None:
    a = obtener_actividad(db, id_actividad)
    if not _fila_actividad(db, a)["se_puede_borrar"]:
        raise _error(409, "No se puede borrar: la actividad tiene salas. Borra primero las salas que no tienen partidas.")
    db.execute(text("delete from evaluacion.actividad_preguntas where id_actividad = :a"), {"a": id_actividad})
    db.flush()
    db.expire(a)
    db.execute(text("delete from evaluacion.actividades where id_actividad = :a"), {"a": id_actividad})
    db.flush()


# ================================================================= salas
def _codigo_sala(db: Session) -> str:
    alfabeto = "".join(c for c in string.ascii_uppercase + string.digits if c not in "0O1I")
    for _ in range(30):
        c = "".join(random.choices(alfabeto, k=6))
        if not db.execute(select(Sesion.id_sesion).where(Sesion.codigo_sesion == c)).first():
            return c
    raise _error(500, "No se pudo generar un código de sala único.")


def obtener_sala(db: Session, id_sesion: int) -> Sesion:
    s = db.get(Sesion, id_sesion)
    if not s:
        raise _error(404, "No existe esa sala.")
    return s


def _fila_sala(db: Session, s: Sesion, conteos: dict | None = None) -> dict:
    nombre_act = db.get(Actividad, s.id_actividad).nombre if s.id_actividad else None
    curso = db.execute(select(Curso.curso, CursoAnio.anio).join(CursoAnio, CursoAnio.id_curso == Curso.id_curso)
                       .where(CursoAnio.id_curso_anio == s.id_curso_anio)).first()
    docente = db.get(Usuario, s.id_docente).nombre_usuario if s.id_docente else None
    if conteos is not None:
        n_part, n_fin = conteos.get(s.id_sesion, (0, 0))
    else:
        n_part, n_fin = db.execute(select(func.count(), func.count(Participacion.fecha_fin)).where(Participacion.id_sesion == s.id_sesion)).one()
    return {"id_sesion": s.id_sesion, "codigo": s.codigo_sesion, "id_actividad": s.id_actividad, "actividad": nombre_act,
            "id_curso_anio": s.id_curso_anio, "curso": f"{curso[0]} {curso[1]}" if curso else None, "docente": docente,
            "id_docente": s.id_docente, "grupo_exp": s.grupo_exp, "estado": estado_sala(s),
            "inicio_chile": utc_a_chile(s.fecha_inicio), "fin_chile": utc_a_chile(s.fecha_fin),
            "n_participantes": int(n_part or 0), "n_finalizaron": int(n_fin or 0)}


def listar_salas(db: Session) -> list[dict]:
    conteos = {i: (n, f) for i, n, f in db.execute(
        select(Participacion.id_sesion, func.count(), func.count(Participacion.fecha_fin)).group_by(Participacion.id_sesion)).all()}
    return [_fila_sala(db, s, conteos) for s in db.execute(select(Sesion).order_by(Sesion.id_sesion.desc())).scalars()]


def _resolver_fechas(datos: dict) -> tuple[datetime, datetime]:
    if datos.get("ahora_horas"):
        horas = float(datos["ahora_horas"])
        if horas <= 0 or horas > 24 * 60:
            raise _error(422, "Las horas deben estar entre 0 y 1440.")
        ini = datetime.utcnow() - timedelta(minutes=5)
        return ini, ini + timedelta(hours=horas)
    if not datos.get("inicio") or not datos.get("fin"):
        raise _error(422, "Indica cuándo empieza y cuándo termina la sala (o «activa desde ahora por N horas»).")
    ini, fin = chile_a_utc(datos["inicio"]), chile_a_utc(datos["fin"])
    if fin <= ini:
        raise _error(422, "La sala debe terminar después de empezar.")
    return ini, fin


def crear_sala(db: Session, datos: dict, id_docente_defecto: int) -> Sesion:
    obtener_actividad(db, datos["id_actividad"])
    if not db.get(CursoAnio, datos["id_curso_anio"]):
        raise _error(404, "No existe ese curso.")
    grupo = datos.get("grupo_exp") or None
    if grupo and grupo not in GRUPOS_EXP:
        raise _error(422, "El grupo debe ser G1, G2, G3 o Papel.")
    ini, fin = _resolver_fechas(datos)
    id_doc = datos.get("id_docente") or id_docente_defecto
    doc = db.get(Usuario, id_doc)
    if not doc or not doc.rol or doc.rol.nombre != "Docente":
        raise _error(422, "El responsable de la sala debe ser un docente.")
    s = Sesion(codigo_sesion=_codigo_sala(db), id_actividad=datos["id_actividad"], id_curso_anio=datos["id_curso_anio"],
               id_docente=id_doc, grupo_exp=grupo, fecha_inicio=ini, fecha_fin=fin)
    db.add(s)
    db.flush()
    from app.modules.ia.service import copiar_plantillas_del_paquete
    copiar_plantillas_del_paquete(db, s.id_sesion)
    return s


def actualizar_sala(db: Session, id_sesion: int, datos: dict) -> dict:
    s = obtener_sala(db, id_sesion)
    cambios: dict = {}
    if datos.get("inicio") is not None or datos.get("fin") is not None:
        ini = chile_a_utc(datos["inicio"]) if datos.get("inicio") else s.fecha_inicio
        fin = chile_a_utc(datos["fin"]) if datos.get("fin") else s.fecha_fin
        if fin <= ini:
            raise _error(422, "La sala debe terminar después de empezar.")
        s.fecha_inicio, s.fecha_fin = ini, fin
        cambios["fechas"] = True
    if "grupo_exp" in datos and (datos["grupo_exp"] or None) != s.grupo_exp:
        nuevo = datos["grupo_exp"] or None
        if nuevo and nuevo not in GRUPOS_EXP:
            raise _error(422, "El grupo debe ser G1, G2, G3 o Papel.")
        hay = db.execute(select(func.count()).select_from(Participacion).where(Participacion.id_sesion == id_sesion)).scalar()
        hay_asig = db.execute(text("select count(*) from ia.asignaciones_contextualizacion where id_sesion = :s"), {"s": id_sesion}).scalar()
        if hay or hay_asig:
            raise _error(409, "La sala ya tiene participantes o plantillas asignadas: no se puede cambiar el grupo experimental.")
        s.grupo_exp = nuevo
        cambios["grupo_exp"] = nuevo
    if datos.get("id_docente"):
        doc = db.get(Usuario, datos["id_docente"])
        if not doc or not doc.rol or doc.rol.nombre != "Docente":
            raise _error(422, "El responsable de la sala debe ser un docente.")
        if s.id_docente != doc.id_usuario:
            s.id_docente = doc.id_usuario
            cambios["id_docente"] = doc.id_usuario
    db.flush()
    return cambios


def extender_sala(db: Session, id_sesion: int, horas: float) -> Sesion:
    """Alarga la sala `horas` desde el fin actual (o desde ahora si ya terminó). Si estaba cerrada, se reabre."""
    if horas <= 0 or horas > 24 * 60:
        raise _error(422, "Las horas deben estar entre 0 y 1440.")
    s = obtener_sala(db, id_sesion)
    ahora = datetime.utcnow()
    base = s.fecha_fin if s.fecha_fin and s.fecha_fin > ahora else ahora
    s.fecha_fin = base + timedelta(hours=horas)
    if s.fecha_inicio and s.fecha_inicio > ahora:
        s.fecha_inicio = ahora - timedelta(minutes=5)
    db.flush()
    return s


def cerrar_sala(db: Session, id_sesion: int) -> None:
    """Cierra la sala ahora y calcula su analítica (confirma la transacción)."""
    obtener_sala(db, id_sesion)
    an_service.cerrar_sesion_manual(db, id_sesion)


def detalle_sala(db: Session, id_sesion: int) -> dict:
    s = obtener_sala(db, id_sesion)
    d = _fila_sala(db, s)
    filas = db.execute(select(Participacion, Usuario).join(Usuario, Usuario.id_usuario == Participacion.id_usuario)
                       .where(Participacion.id_sesion == id_sesion).order_by(Usuario.nombre_usuario)).all()
    d["participantes"] = [{"id_usuario": u.id_usuario, "numero_estudiante": u.numero_estudiante, "nombre": u.nombre_usuario,
                           "finalizo": p.fecha_fin is not None, "descubiertas": p.total_descubiertas,
                           "total_preguntas": p.total_preguntas_actividad, "correctas": p.total_respondidas_correctas} for p, u in filas]
    d["preparacion"] = preparacion_sala(db, s)
    d["acceso"] = acceso_sala(db, s)
    return d


def acceso_sala(db: Session, s: Sesion) -> dict:
    """Quiénes pueden ver la sala: sin lista = todos los docentes del curso; con lista, solo los elegidos."""
    docentes = db.execute(select(Usuario.id_usuario, Usuario.nombre_usuario).join(DocenteCurso, DocenteCurso.id_usuario == Usuario.id_usuario)
                          .where(DocenteCurso.id_curso_anio == s.id_curso_anio).order_by(Usuario.nombre_usuario)).all()
    elegidos = acceso.ids_elegidos(db, s.id_sesion)
    return {"restringida": bool(elegidos), "ids_docentes": [i for i, _ in docentes if i in elegidos],
            "docentes_curso": [{"id_usuario": i, "nombre": n, "es_responsable": i == s.id_docente} for i, n in docentes]}


def guardar_acceso_sala(db: Session, id_sesion: int, ids_docentes: list[int] | None) -> None:
    """`None` o vacío = la ven todos los docentes del curso. Si no, solo los elegidos (deben ser docentes de ese curso). No confirma."""
    s = obtener_sala(db, id_sesion)
    ids = sorted(set(ids_docentes or []))
    if ids:
        validos = {i for i, in db.execute(select(DocenteCurso.id_usuario).where(DocenteCurso.id_curso_anio == s.id_curso_anio))}
        ajenos = [i for i in ids if i not in validos]
        if ajenos:
            raise HTTPException(422, "Solo puedes elegir docentes asignados al curso de la sala.")
    acceso.guardar(db, id_sesion, ids)


def preparacion_sala(db: Session, s: Sesion) -> dict:
    """Lista de comprobación para saber si la sala está lista para jugar."""
    n_preg = db.execute(select(func.count()).select_from(ActividadPregunta).where(ActividadPregunta.id_actividad == s.id_actividad)).scalar() or 0
    alumnos = select(Matricula.id_usuario).join(Usuario, Usuario.id_usuario == Matricula.id_usuario).join(Rol, Rol.id_rol == Usuario.id_rol) \
        .where(Matricula.id_curso_anio == s.id_curso_anio, Matricula.activa.is_(True), Rol.nombre == "Alumno", Usuario.activo.is_(True))
    n_matr = db.execute(select(func.count()).select_from(alumnos.subquery())).scalar() or 0
    n_int = db.execute(select(func.count(func.distinct(PerfilInteres.id_usuario))).where(PerfilInteres.id_usuario.in_(alumnos))).scalar() or 0
    n_apr = db.execute(text("select count(*) from ia.contextualizaciones where id_sesion = :s and estado = 'aprobada'"), {"s": s.id_sesion}).scalar() or 0
    n_asig = db.execute(text("select count(*) from ia.asignaciones_contextualizacion where id_sesion = :s"), {"s": s.id_sesion}).scalar() or 0
    return {"preguntas": int(n_preg), "matriculados": int(n_matr), "con_intereses": int(n_int), "plantillas_aprobadas": int(n_apr),
            "asignaciones": int(n_asig), "grupo_exp": s.grupo_exp, "requiere_plantillas": s.grupo_exp == "G3", "estado": estado_sala(s)}


def reiniciar_participacion(db: Session, id_sesion: int, id_usuario: int) -> bool:
    """Borra la partida de una persona en esta sala para que pueda volver a jugar. Confirma la transacción."""
    obtener_sala(db, id_sesion)
    p = db.execute(select(Participacion).where(Participacion.id_sesion == id_sesion, Participacion.id_usuario == id_usuario)).scalar_one_or_none()
    if not p:
        return False
    db.delete(p)
    db.commit()
    if an_repo.get_snapshot_por_sesion(db, id_sesion):
        an_service.recalcular_snapshot_sesion(db, id_sesion, forzar=True)
    return True


def eliminar_sala(db: Session, id_sesion: int) -> None:
    s = obtener_sala(db, id_sesion)
    if db.execute(select(func.count()).select_from(Participacion).where(Participacion.id_sesion == id_sesion)).scalar():
        raise _error(409, "No se puede borrar: la sala ya tiene partidas. Ciérrala en su lugar.")
    db.delete(s)
    db.flush()
