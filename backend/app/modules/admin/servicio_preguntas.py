"""Preguntas, objetivos de aprendizaje (OA) y ejes: lógica compartida por el panel de administración y los scripts.

Reglas de seguridad (para no romper la analítica):
- Una pregunta con partidas o contextualizaciones **no** puede cambiar de alternativa correcta ni agregar/quitar
  alternativas; sí se pueden corregir textos, notas, OA, dificultad y explicación. Para otra estructura: «Duplicar».
- Solo se borra lo que no tiene datos asociados.
"""
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from app.modules.analytics.explicaciones import FUENTE_DOCENTE, hash_contenido
from app.modules.analytics.models import ExplicacionPregunta
from app.modules.evaluacion.models import (
    Alternativa, EjeTematico, ObjetivoAprendizaje, Pregunta, PreguntaAlternativa, PreguntaEje, PreguntaOA,
)

TIPOS = ("alternativas",)
DIFICULTADES = ("Baja", "Media", "Alta")


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


# ================================================================= uso de una pregunta
_CONSULTAS_USO = {
    "actividades": "select count(*) from evaluacion.actividad_preguntas where id_pregunta = :p",
    "partidas": ("select (select count(*) from evaluacion.resultados_pregunta where id_pregunta = :p)"
                 " + (select count(*) from evaluacion.intentos_pregunta where id_pregunta = :p)"),
    "analitica": ("select (select count(*) from analitica.respuesta_estudiante_pregunta where id_pregunta = :p)"
                  " + (select count(*) from analitica.desempeno_curso_pregunta where id_pregunta = :p)"),
    "contextualizaciones": "select count(*) from ia.contextualizaciones where id_pregunta = :p",
}


def uso_pregunta(db: Session, id_pregunta: int) -> dict:
    """Cuántos datos dependen de la pregunta (decide qué se puede editar o borrar)."""
    uso = {k: int(db.execute(text(q), {"p": id_pregunta}).scalar() or 0) for k, q in _CONSULTAS_USO.items()}
    uso["estructura_bloqueada"] = bool(uso["partidas"] or uso["analitica"] or uso["contextualizaciones"])
    uso["se_puede_borrar"] = not any(uso[k] for k in _CONSULTAS_USO)
    return uso


# ================================================================= OA y ejes
def oas_por_codigo(db: Session, codigos: list[str] | None, niveles: list[str | None] | None = None) -> list[ObjetivoAprendizaje]:
    """OA a partir de su código. Los códigos se repiten entre cursos («OA 3» existe en 1º y en 3º Medio):
    si hay más de uno y no se indicó el nivel, se rechaza en vez de elegir uno al azar."""
    salida = []
    for i, cod in enumerate(codigos or []):
        nivel = niveles[i] if niveles and i < len(niveles) else None
        consulta = select(ObjetivoAprendizaje).where(ObjetivoAprendizaje.codigo == cod)
        if nivel:
            consulta = consulta.where(ObjetivoAprendizaje.nivel == nivel)
        coincidencias = db.execute(consulta.order_by(ObjetivoAprendizaje.id_oa)).scalars().all()
        if not coincidencias:
            raise _error(422, f"No existe el OA {cod!r}" + (f" de {nivel}." if nivel else "."))
        if len(coincidencias) > 1:
            niv = ", ".join(sorted({o.nivel or "sin nivel" for o in coincidencias}))
            raise _error(422, f"El código {cod!r} existe en varios cursos ({niv}): indica de cuál es.")
        salida.append(coincidencias[0])
    return salida


def oas_por_id(db: Session, ids: list[int] | None) -> list[ObjetivoAprendizaje]:
    salida = []
    for id_oa in dict.fromkeys(ids or []):
        oa = db.get(ObjetivoAprendizaje, id_oa)
        if not oa:
            raise _error(422, f"No existe el OA número {id_oa}.")
        salida.append(oa)
    return salida


def resolver_oas(db: Session, datos: dict) -> list[ObjetivoAprendizaje]:
    """Prioridad: `ids_oa` (panel) → `oa_ref` [{codigo, nivel}] (paquetes exportados) → `oa` (códigos sueltos)."""
    if datos.get("ids_oa") is not None:
        return oas_por_id(db, datos["ids_oa"])
    if datos.get("oa_ref"):
        return oas_por_codigo(db, [r["codigo"] for r in datos["oa_ref"]], [r.get("nivel") for r in datos["oa_ref"]])
    return oas_por_codigo(db, datos.get("oa"))


def _asignar_oas(db: Session, id_pregunta: int, oas: list[ObjetivoAprendizaje]) -> None:
    db.execute(text("delete from evaluacion.pregunta_oa where id_pregunta = :p"), {"p": id_pregunta})
    db.execute(text("delete from evaluacion.pregunta_eje where id_pregunta = :p"), {"p": id_pregunta})
    db.flush()
    for oa in oas:
        db.add(PreguntaOA(id_pregunta=id_pregunta, id_oa=oa.id_oa))
        if not db.get(PreguntaEje, (id_pregunta, oa.id_eje)):
            db.add(PreguntaEje(id_pregunta=id_pregunta, id_eje=oa.id_eje))
    db.flush()


# ================================================================= crear
def validar_alternativas(alts: list[dict], enunciado: str = "") -> None:
    if len(alts) < 2 or sum(1 for x in alts if x.get("es_correcta")) != 1:
        raise _error(422, "La pregunta necesita al menos 2 alternativas y exactamente 1 correcta.")
    if any(not str(x.get("texto", "")).strip() for x in alts):
        raise _error(422, "Ninguna alternativa puede quedar vacía.")


def crear_pregunta(db: Session, p: dict, id_docente: int | None) -> Pregunta:
    """Crea una pregunta con sus alternativas, OA y (opcional) explicación del docente. No confirma."""
    if not str(p.get("enunciado", "")).strip():
        raise _error(422, "Falta el enunciado.")
    alts = p["alternativas"]
    validar_alternativas(alts)
    oas = resolver_oas(db, p)
    preg = Pregunta(enunciado=p["enunciado"].strip(), tipo=p.get("tipo") or "alternativas", dificultad=p.get("dificultad"),
                    activa=p.get("activa", True), creada_por=id_docente)
    db.add(preg)
    db.flush()
    for i, alt in enumerate(alts, start=1):
        al = Alternativa(texto=alt["texto"].strip())
        db.add(al)
        db.flush()
        nota = (alt.get("nota_error") or "").strip() or None
        nota = nota if not alt.get("es_correcta") else None
        db.add(PreguntaAlternativa(id_pregunta=preg.id_pregunta, id_alternativa=al.id_alternativa,
                                   es_correcta=bool(alt.get("es_correcta")), orden=alt.get("orden") or i,
                                   nota_error=nota, nota_error_autor=id_docente if nota else None))
    _asignar_oas(db, preg.id_pregunta, oas)
    _guardar_explicacion(db, preg.id_pregunta, p.get("explicacion"), id_docente)
    db.flush()
    return preg


def _guardar_explicacion(db: Session, id_pregunta: int, texto: str | None, id_docente: int | None) -> bool:
    """Guarda el paso a paso del docente como versión nueva si cambió. Devuelve True si hubo cambio."""
    texto = (texto or "").strip()
    actual = explicacion_docente(db, id_pregunta)
    hash_actual = hash_contenido_pregunta(db, id_pregunta)
    if not texto or (actual and actual.procedimiento.strip() == texto and actual.contenido_hash == hash_actual):
        return False
    version = (db.execute(select(func.max(ExplicacionPregunta.version)).where(ExplicacionPregunta.id_pregunta == id_pregunta)).scalar() or 0) + 1
    # El hash es el del contenido real de la pregunta: así el paso a paso se reconoce como vigente en los resultados y en el refuerzo.
    db.add(ExplicacionPregunta(id_pregunta=id_pregunta, version=version, contenido_hash=hash_actual, procedimiento=texto,
                               fuente=FUENTE_DOCENTE, validada_por=id_docente, validada_en=datetime.utcnow()))
    db.flush()
    return True


def hash_contenido_pregunta(db: Session, id_pregunta: int) -> str:
    """Huella del enunciado y las alternativas actuales, igual a la que usa la analítica para dar por vigente un paso a paso."""
    p = db.get(Pregunta, id_pregunta)
    filas = db.execute(select(PreguntaAlternativa, Alternativa).join(Alternativa, Alternativa.id_alternativa == PreguntaAlternativa.id_alternativa)
                       .where(PreguntaAlternativa.id_pregunta == id_pregunta)).all()
    filas.sort(key=lambda f: (f[0].orden or 0, f[0].id_alternativa))
    return hash_contenido(dict(enunciado=p.enunciado, alternativas=[
        dict(id_alternativa=a.id_alternativa, texto=a.texto, es_correcta=bool(pa.es_correcta)) for pa, a in filas]))


def explicacion_docente(db: Session, id_pregunta: int) -> ExplicacionPregunta | None:
    return db.execute(select(ExplicacionPregunta).where(ExplicacionPregunta.id_pregunta == id_pregunta, ExplicacionPregunta.validada_por.isnot(None))
                      .order_by(ExplicacionPregunta.version.desc())).scalars().first()


# ================================================================= leer
def obtener(db: Session, id_pregunta: int) -> Pregunta:
    p = db.get(Pregunta, id_pregunta)
    if not p:
        raise _error(404, "No existe esa pregunta.")
    return p


def _oas_de(db: Session, id_pregunta: int) -> list[ObjetivoAprendizaje]:
    return list(db.execute(select(ObjetivoAprendizaje).join(PreguntaOA, PreguntaOA.id_oa == ObjetivoAprendizaje.id_oa)
                           .where(PreguntaOA.id_pregunta == id_pregunta).order_by(ObjetivoAprendizaje.nivel, ObjetivoAprendizaje.codigo)).scalars().all())


def _codigos_oa(db: Session, id_pregunta: int) -> list[str]:
    return [o.codigo for o in _oas_de(db, id_pregunta)]


def etiqueta_oa(o: ObjetivoAprendizaje) -> str:
    return f"{o.codigo} · {o.nivel}" if o.nivel else (o.codigo or "OA")


def pregunta_a_dict(db: Session, p: Pregunta) -> dict:
    """Formato de intercambio (el mismo del paquete de contenido): enunciado, alternativas, OA y paso a paso del docente."""
    pas = sorted(p.alternativas_asociadas, key=lambda x: x.orden or 0)
    exp = explicacion_docente(db, p.id_pregunta)
    return {
        "enunciado": p.enunciado, "tipo": p.tipo, "dificultad": p.dificultad, "oa": _codigos_oa(db, p.id_pregunta),
        "oa_ref": [{"codigo": o.codigo, "nivel": o.nivel} for o in _oas_de(db, p.id_pregunta)],
        "alternativas": [{"texto": x.alternativa.texto, "es_correcta": bool(x.es_correcta), "orden": x.orden,
                          "nota_error": x.nota_error} for x in pas],
        "explicacion": exp.procedimiento if exp else None,
    }


def detalle(db: Session, id_pregunta: int) -> dict:
    p = obtener(db, id_pregunta)
    d = pregunta_a_dict(db, p)
    from app.modules.auth.models import Usuario
    alts = []
    for x in sorted(p.alternativas_asociadas, key=lambda x: x.orden or 0):
        autor = db.get(Usuario, x.nota_error_autor).nombre_usuario if x.nota_error_autor else None
        alts.append({"id_alternativa": x.id_alternativa, "texto": x.alternativa.texto, "es_correcta": bool(x.es_correcta),
                     "orden": x.orden, "nota_error": x.nota_error, "nota_error_autor": autor})
    return {"id_pregunta": p.id_pregunta, "enunciado": p.enunciado, "tipo": p.tipo, "dificultad": p.dificultad,
            "activa": bool(p.activa), "oa": d["oa"], "ids_oa": [o.id_oa for o in _oas_de(db, id_pregunta)], "alternativas": alts, "explicacion": d["explicacion"],
            "uso": uso_pregunta(db, p.id_pregunta)}


def listar(db: Session, q: str | None, id_oa: int | None, activa: bool | None, limite: int, offset: int) -> list[dict]:
    stmt = select(Pregunta).order_by(Pregunta.id_pregunta.desc())
    if q:
        stmt = stmt.where(Pregunta.enunciado.ilike(f"%{q.strip()}%"))
    if activa is not None:
        stmt = stmt.where(Pregunta.activa.is_(activa))
    if id_oa:
        stmt = stmt.where(Pregunta.id_pregunta.in_(select(PreguntaOA.id_pregunta).where(PreguntaOA.id_oa == id_oa)))
    filas = db.execute(stmt.limit(limite).offset(offset)).scalars().all()
    salida = []
    for p in filas:
        n_act = db.execute(text("select count(*) from evaluacion.actividad_preguntas where id_pregunta = :p"), {"p": p.id_pregunta}).scalar()
        n_res = db.execute(text("select count(*) from evaluacion.resultados_pregunta where id_pregunta = :p"), {"p": p.id_pregunta}).scalar()
        salida.append({"id_pregunta": p.id_pregunta, "enunciado": p.enunciado, "dificultad": p.dificultad, "activa": bool(p.activa),
                       "oa": [etiqueta_oa(o) for o in _oas_de(db, p.id_pregunta)], "n_actividades": int(n_act or 0), "n_respuestas": int(n_res or 0)})
    return salida


# ================================================================= editar
def actualizar_pregunta(db: Session, id_pregunta: int, datos: dict, id_docente: int | None) -> dict:
    """Edita una pregunta respetando las reglas de seguridad. Devuelve qué cambió (para la auditoría). No confirma."""
    p = obtener(db, id_pregunta)
    uso = uso_pregunta(db, id_pregunta)
    cambios: dict = {}

    if "enunciado" in datos and datos["enunciado"] is not None:
        nuevo = datos["enunciado"].strip()
        if not nuevo:
            raise _error(422, "El enunciado no puede quedar vacío.")
        if nuevo != p.enunciado:
            p.enunciado = nuevo
            cambios["enunciado"] = True
    for campo in ("dificultad", "activa"):
        if campo in datos and datos[campo] is not None and getattr(p, campo) != datos[campo]:
            setattr(p, campo, datos[campo])
            cambios[campo] = datos[campo]

    if datos.get("alternativas") is not None:
        if _editar_alternativas(db, p, datos["alternativas"], uso["estructura_bloqueada"], id_docente):
            cambios["alternativas"] = True
    if datos.get("ids_oa") is not None or datos.get("oa") is not None:
        nuevos = resolver_oas(db, datos)
        if sorted(o.id_oa for o in nuevos) != sorted(o.id_oa for o in _oas_de(db, id_pregunta)):
            _asignar_oas(db, id_pregunta, nuevos)
            cambios["oa"] = [o.id_oa for o in nuevos]
    if "explicacion" in datos and datos["explicacion"] is not None:
        if _guardar_explicacion(db, id_pregunta, datos["explicacion"], id_docente):
            cambios["explicacion"] = True
    elif cambios.get("enunciado") or cambios.get("alternativas"):
        # Corregir un texto no debe dejar sin paso a paso a la pregunta: el del docente sigue valiendo para la versión corregida.
        db.flush()
        vigente = explicacion_docente(db, id_pregunta)
        if vigente:
            vigente.contenido_hash = hash_contenido_pregunta(db, id_pregunta)
    db.flush()
    return cambios


def _editar_alternativas(db: Session, p: Pregunta, nuevas: list[dict], bloqueada: bool, id_docente: int | None) -> bool:
    validar_alternativas(nuevas)
    actuales = {x.id_alternativa: x for x in p.alternativas_asociadas}
    ids_nuevos = {a.get("id_alternativa") for a in nuevas if a.get("id_alternativa")}
    if ids_nuevos - set(actuales):
        raise _error(422, "Una alternativa no pertenece a esta pregunta.")
    cambio = False
    if bloqueada:
        if ids_nuevos != set(actuales) or len(nuevas) != len(actuales):
            raise _error(409, "Esta pregunta ya tiene respuestas o plantillas: no se pueden agregar ni quitar alternativas. Usa «Duplicar» para hacer una versión nueva.")
        for a in nuevas:
            if bool(a.get("es_correcta")) != bool(actuales[a["id_alternativa"]].es_correcta):
                raise _error(409, "Esta pregunta ya tiene respuestas o plantillas: no se puede cambiar la alternativa correcta. Usa «Duplicar» para hacer una versión nueva.")
    # quitar las que ya no están (solo posible sin datos)
    for id_alt, pa in list(actuales.items()):
        if id_alt not in ids_nuevos:
            db.delete(pa)
            db.flush()
            db.execute(text("delete from evaluacion.alternativas where id_alternativa = :a"), {"a": id_alt})
            cambio = True
    for i, a in enumerate(nuevas, start=1):
        texto = a["texto"].strip()
        nota = (a.get("nota_error") or "").strip() or None
        if a.get("es_correcta"):
            nota = None
        if a.get("id_alternativa"):
            pa = actuales[a["id_alternativa"]]
            if pa.alternativa.texto != texto:
                pa.alternativa.texto = texto
                cambio = True
            if pa.nota_error != nota:
                pa.nota_error = nota
                pa.nota_error_autor = id_docente if nota else None
                cambio = True
            if pa.orden != i:
                pa.orden = i
                cambio = True
            pa.es_correcta = bool(a.get("es_correcta"))
        else:
            al = Alternativa(texto=texto)
            db.add(al)
            db.flush()
            db.add(PreguntaAlternativa(id_pregunta=p.id_pregunta, id_alternativa=al.id_alternativa, es_correcta=bool(a.get("es_correcta")),
                                       orden=i, nota_error=nota, nota_error_autor=id_docente if nota else None))
            cambio = True
    db.flush()
    db.expire(p, ["alternativas_asociadas"])
    return cambio


def duplicar_pregunta(db: Session, id_pregunta: int, id_docente: int | None) -> Pregunta:
    d = pregunta_a_dict(db, obtener(db, id_pregunta))
    for a in d["alternativas"]:
        a.pop("orden", None)
    return crear_pregunta(db, d, id_docente)


def eliminar_pregunta(db: Session, id_pregunta: int) -> None:
    p = obtener(db, id_pregunta)
    uso = uso_pregunta(db, id_pregunta)
    if not uso["se_puede_borrar"]:
        partes = [f"{uso[k]} {etq}" for k, etq in (("actividades", "actividad(es)"), ("partidas", "registro(s) de partidas"),
                                                    ("analitica", "dato(s) de analítica"), ("contextualizaciones", "plantilla(s) de IA")) if uso[k]]
        raise _error(409, "No se puede borrar: la pregunta está en uso (" + ", ".join(partes) + "). Puedes desactivarla para que no se ofrezca más.")
    ids_alt = [x.id_alternativa for x in p.alternativas_asociadas]
    for t in ("pregunta_oa", "pregunta_eje", "pregunta_alternativa"):
        db.execute(text(f"delete from evaluacion.{t} where id_pregunta = :p"), {"p": id_pregunta})
    db.execute(text("delete from analitica.explicaciones_pregunta where id_pregunta = :p"), {"p": id_pregunta})
    db.flush()
    if ids_alt:
        db.execute(text("delete from evaluacion.alternativas where id_alternativa = any(:ids)"), {"ids": ids_alt})
    db.expire(p)
    db.execute(text("delete from evaluacion.preguntas where id_pregunta = :p"), {"p": id_pregunta})
    db.flush()


# ================================================================= OA y ejes (CRUD)
def listar_ejes(db: Session) -> list[dict]:
    ejes = db.execute(select(EjeTematico).order_by(EjeTematico.id_eje)).scalars().all()
    salida = []
    for e in ejes:
        n_oa = db.execute(select(func.count()).select_from(ObjetivoAprendizaje).where(ObjetivoAprendizaje.id_eje == e.id_eje)).scalar()
        salida.append({"id_eje": e.id_eje, "nombre": e.nombre, "descripcion": e.descripcion, "nivel": e.nivel,
                       "asignatura": e.asignatura, "n_oa": int(n_oa or 0)})
    return salida


def listar_oas(db: Session) -> list[dict]:
    filas = db.execute(select(ObjetivoAprendizaje, EjeTematico.nombre).join(EjeTematico, EjeTematico.id_eje == ObjetivoAprendizaje.id_eje)
                       .order_by(ObjetivoAprendizaje.nivel, ObjetivoAprendizaje.codigo)).all()
    conteo = dict(db.execute(select(PreguntaOA.id_oa, func.count()).group_by(PreguntaOA.id_oa)).all())
    return [{"id_oa": o.id_oa, "codigo": o.codigo, "descripcion": o.descripcion, "nivel": o.nivel, "asignatura": o.asignatura,
             "id_eje": o.id_eje, "eje": eje, "nombre_sencillo": o.nombre_sencillo, "explicacion_sencilla": o.explicacion_sencilla,
             "n_preguntas": int(conteo.get(o.id_oa, 0))} for o, eje in filas]


def _obtener_oa(db: Session, id_oa: int) -> ObjetivoAprendizaje:
    oa = db.get(ObjetivoAprendizaje, id_oa)
    if not oa:
        raise _error(404, "No existe ese OA.")
    return oa


def _obtener_eje(db: Session, id_eje: int) -> EjeTematico:
    eje = db.get(EjeTematico, id_eje)
    if not eje:
        raise _error(404, "No existe ese eje.")
    return eje


def crear_oa(db: Session, datos: dict) -> ObjetivoAprendizaje:
    codigo = (datos.get("codigo") or "").strip()
    if not codigo or not (datos.get("descripcion") or "").strip():
        raise _error(422, "El OA necesita código y descripción.")
    if db.execute(select(ObjetivoAprendizaje).where(ObjetivoAprendizaje.codigo == codigo, ObjetivoAprendizaje.nivel == datos.get("nivel"))).first():
        raise _error(409, "Ya existe un OA con ese código en ese nivel.")
    _obtener_eje(db, datos["id_eje"])
    oa = ObjetivoAprendizaje(codigo=codigo, descripcion=datos["descripcion"].strip(), asignatura=datos.get("asignatura"),
                             nivel=datos.get("nivel"), id_eje=datos["id_eje"], nombre_sencillo=(datos.get("nombre_sencillo") or None),
                             explicacion_sencilla=(datos.get("explicacion_sencilla") or None))
    db.add(oa)
    db.flush()
    return oa


def actualizar_oa(db: Session, id_oa: int, datos: dict) -> dict:
    oa = _obtener_oa(db, id_oa)
    cambios = {}
    for campo in ("codigo", "descripcion", "asignatura", "nivel", "nombre_sencillo", "explicacion_sencilla", "id_eje"):
        if campo not in datos or datos[campo] is None:
            continue
        valor = datos[campo].strip() if isinstance(datos[campo], str) else datos[campo]
        if campo in ("codigo", "descripcion") and not valor:
            raise _error(422, f"El campo {campo} no puede quedar vacío.")
        if campo == "id_eje":
            _obtener_eje(db, valor)
        if getattr(oa, campo) != valor:
            setattr(oa, campo, valor or None if campo in ("nombre_sencillo", "explicacion_sencilla") else valor)
            cambios[campo] = valor
    db.flush()
    return cambios


def eliminar_oa(db: Session, id_oa: int) -> None:
    oa = _obtener_oa(db, id_oa)
    usos = db.execute(text("""select (select count(*) from evaluacion.pregunta_oa where id_oa = :o)
                              + (select count(*) from analitica.desempeno_estudiante_oa where id_oa = :o)
                              + (select count(*) from analitica.desempeno_curso_oa where id_oa = :o)"""), {"o": id_oa}).scalar()
    if usos:
        raise _error(409, "No se puede borrar: el OA tiene preguntas o resultados asociados.")
    db.delete(oa)
    db.flush()


def crear_eje(db: Session, datos: dict) -> EjeTematico:
    nombre = (datos.get("nombre") or "").strip()
    if not nombre:
        raise _error(422, "El eje necesita un nombre.")
    eje = EjeTematico(nombre=nombre, descripcion=datos.get("descripcion"), nivel=datos.get("nivel"), asignatura=datos.get("asignatura"))
    db.add(eje)
    db.flush()
    return eje


def actualizar_eje(db: Session, id_eje: int, datos: dict) -> dict:
    eje = _obtener_eje(db, id_eje)
    cambios = {}
    for campo in ("nombre", "descripcion", "nivel", "asignatura"):
        if campo in datos and datos[campo] is not None:
            valor = datos[campo].strip()
            if campo == "nombre" and not valor:
                raise _error(422, "El nombre no puede quedar vacío.")
            if getattr(eje, campo) != valor:
                setattr(eje, campo, valor)
                cambios[campo] = valor
    db.flush()
    return cambios


def eliminar_eje(db: Session, id_eje: int) -> None:
    eje = _obtener_eje(db, id_eje)
    usos = db.execute(text("""select (select count(*) from evaluacion.objetivos_aprendizaje where id_eje = :e)
                              + (select count(*) from evaluacion.pregunta_eje where id_eje = :e)
                              + (select count(*) from analitica.desempeno_estudiante_eje where id_eje = :e)
                              + (select count(*) from analitica.desempeno_curso_eje where id_eje = :e)"""), {"e": id_eje}).scalar()
    if usos:
        raise _error(409, "No se puede borrar: el eje tiene OA, preguntas o resultados asociados.")
    db.delete(eje)
    db.flush()
