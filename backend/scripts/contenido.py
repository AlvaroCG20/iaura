"""Prepara una instalación nueva: cursos, matrículas, intereses, preguntas, actividades y salas (sesiones).

Se ejecuta desde backend/ con el .env del servidor (en Docker: `docker compose exec backend python -m scripts.contenido ...`).
Todo es idempotente cuando se puede: lo que ya existe se omite, no se duplica. Los formatos de los archivos están en
`docs/DESPLIEGUE.md` y en `scripts/ejemplos/`.

  curso crear --nombre "1º Medio A" --anio 2026 [--institucion "Colegio X" --ciudad Santiago] [--docente 777]
  curso matricular --curso-anio 1 --csv estudiantes.csv          (columna numero_estudiante)
  intereses cargar intereses.json                               (categorías y gustos disponibles)
  intereses asignar perfiles.csv                                (numero_estudiante,categoria,gustos separados por ;)
  preguntas cargar preguntas.json --docente 777                 (enunciado, OA, alternativas, notas de error)
  actividad crear --nombre "Actividad 1" --docente 777 --preguntas 1,2,3 [--tiempo 40] [--max-intentos 3]
  sesion crear --actividad 1 --curso-anio 1 --docente 777 --ahora 24 [--grupo G3]      (activa desde ya por 24 horas)
  sesion crear ... --inicio 2026-11-10T12:00 --fin 2026-11-10T13:00     (¡horas en UTC! Chile = UTC-3 en verano, UTC-4 en invierno)
  oas exportar oas.json --niveles "3º Medio,4º Básico"          (ejes y OA de esos niveles, para llevarlos a otra instalación)
  oas cargar oas.json                                           (crea los ejes y OA que falten; no duplica)
  exportar paquete.json [--actividades 8,9] [--sin-contextualizaciones]     (contenido sin estudiantes ni resultados)
  importar paquete.json --docente 777                           (lleva ese contenido a otra instalación)
"""
import argparse
import csv
import json
import sys
from datetime import datetime, timedelta

import main  # noqa: F401  (registra todos los modelos)
from fastapi import HTTPException
from app.modules.admin import servicio_preguntas as sp
from sqlalchemy import select

from app.db.session import SessionLocal
from app.modules.academico.models import Curso, CursoAnio, DocenteCurso, Institucion, Matricula
from app.modules.auth.models import Usuario
from app.modules.evaluacion.models import (
    Actividad, ActividadPregunta, Alternativa, EjeTematico, ObjetivoAprendizaje, Pregunta, PreguntaAlternativa,
    PreguntaEje, PreguntaOA, Sesion,
)
from app.modules.ia.models import (
    CategoriaInteres, Contextualizacion, ContextualizacionAlternativa, DetalleInteres, PerfilDetalle, PerfilInteres,
)
from app.modules.analytics.models import ExplicacionPregunta
from app.shared.utils import normalizar_numero_estudiante

from app.modules.evaluacion import repository as evaluacion_repository
import random
import string


def salir(msg: str):
    raise SystemExit(f"ERROR: {msg}")


def usuario_por_numero(db, numero: str) -> Usuario:
    u = db.execute(select(Usuario).where(Usuario.numero_estudiante == normalizar_numero_estudiante(numero))).scalar_one_or_none()
    if not u:
        salir(f"No existe la persona con número {numero!r}. Créala antes con scripts.crear_usuarios.")
    return u


def leer_json(ruta: str):
    with open(ruta, encoding="utf-8-sig") as f:
        return json.load(f)


def leer_csv(ruta: str):
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- cursos y matrículas
def curso_crear(db, a):
    inst = None
    if a.institucion:
        inst = db.execute(select(Institucion).where(Institucion.nombre == a.institucion)).scalar_one_or_none()
        if not inst:
            inst = Institucion(nombre=a.institucion, ciudad=a.ciudad or "Sin indicar")
            db.add(inst)
            db.flush()
    q = select(Curso).where(Curso.curso == a.nombre)
    curso = db.execute(q).scalars().first()
    if not curso:
        curso = Curso(curso=a.nombre, id_institucion=inst.id_institucion if inst else None)
        db.add(curso)
        db.flush()
    ca = db.execute(select(CursoAnio).where(CursoAnio.id_curso == curso.id_curso, CursoAnio.anio == a.anio)).scalar_one_or_none()
    if not ca:
        ca = CursoAnio(id_curso=curso.id_curso, anio=a.anio)
        db.add(ca)
        db.flush()
    if a.docente:
        d = usuario_por_numero(db, a.docente)
        if not db.execute(select(DocenteCurso).where(DocenteCurso.id_curso_anio == ca.id_curso_anio,
                                                     DocenteCurso.id_usuario == d.id_usuario)).first():
            db.add(DocenteCurso(id_curso_anio=ca.id_curso_anio, id_usuario=d.id_usuario, asignatura="Matemática"))
    db.commit()
    print(f"Curso «{a.nombre}» {a.anio}: id_curso_anio = {ca.id_curso_anio}")


def curso_matricular(db, a):
    if not db.get(CursoAnio, a.curso_anio):
        salir(f"No existe el curso-año {a.curso_anio}.")
    nuevas = ya = 0
    for fila in leer_csv(a.csv):
        u = usuario_por_numero(db, fila["numero_estudiante"])
        if db.execute(select(Matricula).where(Matricula.id_curso_anio == a.curso_anio,
                                              Matricula.id_usuario == u.id_usuario)).first():
            ya += 1
            continue
        db.add(Matricula(id_curso_anio=a.curso_anio, id_usuario=u.id_usuario, activa=True))
        nuevas += 1
    db.commit()
    print(f"Matrículas nuevas: {nuevas} · ya estaban: {ya}")


# ---------------------------------------------------------------- intereses
def intereses_cargar(db, a):
    datos = leer_json(a.archivo)
    nc = nd = 0
    for cat in datos["categorias"]:
        c = db.execute(select(CategoriaInteres).where(CategoriaInteres.nombre == cat["nombre"])).scalar_one_or_none()
        if not c:
            c = CategoriaInteres(nombre=cat["nombre"], descripcion=cat.get("descripcion"))
            db.add(c)
            db.flush()
            nc += 1
        for d in cat.get("detalles", []):
            if db.execute(select(DetalleInteres).where(DetalleInteres.id_categoria == c.id_categoria,
                                                       DetalleInteres.nombre_detalle == d["nombre_detalle"])).first():
                continue
            db.add(DetalleInteres(id_categoria=c.id_categoria, nombre_detalle=d["nombre_detalle"],
                                  tipo_detalle=d.get("tipo_detalle"), articulo=d.get("articulo"),
                                  genero=d.get("genero"), descripcion=d.get("descripcion")))
            nd += 1
    db.commit()
    print(f"Categorías nuevas: {nc} · gustos nuevos: {nd}")


def intereses_asignar(db, a):
    n = 0
    for fila in leer_csv(a.csv):
        u = usuario_por_numero(db, fila["numero_estudiante"])
        cat = db.execute(select(CategoriaInteres).where(CategoriaInteres.nombre == fila["categoria"].strip())).scalar_one_or_none()
        if not cat:
            salir(f"Categoría desconocida {fila['categoria']!r}. Cárgala con «intereses cargar».")
        perfil = db.execute(select(PerfilInteres).where(PerfilInteres.id_usuario == u.id_usuario,
                                                        PerfilInteres.id_categoria == cat.id_categoria)).scalar_one_or_none()
        if not perfil:
            perfil = PerfilInteres(id_usuario=u.id_usuario, id_categoria=cat.id_categoria)
            db.add(perfil)
            db.flush()
        for nombre in [g.strip() for g in (fila.get("gustos") or "").split(";") if g.strip()]:
            det = db.execute(select(DetalleInteres).where(DetalleInteres.id_categoria == cat.id_categoria,
                                                          DetalleInteres.nombre_detalle == nombre)).scalar_one_or_none()
            if not det:
                salir(f"El gusto {nombre!r} no existe en la categoría {cat.nombre!r}.")
            if not db.get(PerfilDetalle, (perfil.id_perfil, det.id_detalle)):
                db.add(PerfilDetalle(id_perfil=perfil.id_perfil, id_detalle=det.id_detalle))
                n += 1
    db.commit()
    print(f"Gustos asignados: {n}")


# ---------------------------------------------------------------- preguntas
def _oas(db, codigos):
    try:
        return sp.oas_por_codigo(db, codigos)
    except HTTPException as err:
        salir(err.detail)


def _crear_pregunta(db, p: dict, id_docente: int | None) -> Pregunta:
    try:
        return sp.crear_pregunta(db, p, id_docente)
    except HTTPException as err:
        salir(f"{err.detail} ({p.get('enunciado', '')[:50]!r})")


def preguntas_cargar(db, a):
    doc = usuario_por_numero(db, a.docente).id_usuario
    ids = []
    for p in leer_json(a.archivo):
        existente = db.execute(select(Pregunta).where(Pregunta.enunciado == p["enunciado"])).scalars().first()
        if existente:
            ids.append(existente.id_pregunta)
            print(f"  ya existe (id {existente.id_pregunta}): {p['enunciado'][:60]!r}")
            continue
        ids.append(_crear_pregunta(db, p, doc).id_pregunta)
    db.commit()
    print(f"Preguntas listas. ids en el orden del archivo: {','.join(map(str, ids))}")


# ---------------------------------------------------------------- actividades y sesiones
def actividad_crear(db, a):
    doc = usuario_por_numero(db, a.docente).id_usuario
    ids = [int(x) for x in a.preguntas.split(",") if x.strip()]
    if len(ids) != len(set(ids)) or not ids:
        salir("Indica preguntas distintas, p. ej. --preguntas 1,2,3.")
    faltan = set(ids) - evaluacion_repository.ids_preguntas_existentes(db, ids)
    if faltan:
        salir(f"No existen las preguntas {sorted(faltan)}.")
    act = Actividad(nombre=a.nombre, descripcion=a.descripcion, tiempo_limite=a.tiempo, max_intentos=a.max_intentos,
                    creada_por=doc)
    db.add(act)
    db.flush()
    for orden, idp in enumerate(ids, start=1):
        db.add(ActividadPregunta(id_actividad=act.id_actividad, id_pregunta=idp, orden=orden))
    db.commit()
    print(f"Actividad «{a.nombre}»: id_actividad = {act.id_actividad} ({len(ids)} preguntas)")


def _codigo_sala(db) -> str:
    alfabeto = "".join(c for c in string.ascii_uppercase + string.digits if c not in "0O1I")
    for _ in range(20):
        c = "".join(random.choices(alfabeto, k=6))
        if not evaluacion_repository.codigo_sesion_existe(db, c):
            return c
    salir("No se pudo generar un código de sala único.")


def sesion_crear(db, a):
    if not db.get(Actividad, a.actividad):
        salir(f"No existe la actividad {a.actividad}.")
    if not db.get(CursoAnio, a.curso_anio):
        salir(f"No existe el curso-año {a.curso_anio}.")
    if a.si_no_existe:
        ya = db.execute(select(Sesion).where(Sesion.id_actividad == a.actividad, Sesion.id_curso_anio == a.curso_anio)).scalars().first()
        if ya:
            print(f"Ya hay una sala para esa actividad y ese curso (código {ya.codigo_sesion}, id_sesion {ya.id_sesion}): no se crea otra.")
            return
    if a.ahora:
        ini = datetime.utcnow() - timedelta(minutes=5)
        fin = ini + timedelta(hours=a.ahora)
    elif a.inicio and a.fin:
        ini, fin = datetime.fromisoformat(a.inicio), datetime.fromisoformat(a.fin)  # UTC
    else:
        salir("Indica --ahora HORAS, o --inicio y --fin (en UTC).")
    if fin <= ini:
        salir("--fin debe ser posterior a --inicio.")
    doc = usuario_por_numero(db, a.docente).id_usuario
    s = Sesion(codigo_sesion=_codigo_sala(db), id_actividad=a.actividad, id_curso_anio=a.curso_anio, id_docente=doc,
               fecha_inicio=ini, fecha_fin=fin, grupo_exp=a.grupo)
    db.add(s)
    db.flush()
    from app.modules.ia.service import copiar_plantillas_del_paquete
    copiar_plantillas_del_paquete(db, s.id_sesion)
    db.commit()
    print(f"Sala creada: código {s.codigo_sesion} · id_sesion {s.id_sesion} · grupo {a.grupo or '—'}")


# ---------------------------------------------------------------- OA y ejes
def oas_exportar(db, a):
    niveles = [n.strip() for n in a.niveles.split(",") if n.strip()]
    oas = db.execute(select(ObjetivoAprendizaje).where(ObjetivoAprendizaje.nivel.in_(niveles))
                     .order_by(ObjetivoAprendizaje.nivel, ObjetivoAprendizaje.id_oa)).scalars().all()
    if not oas:
        salir(f"No hay OA de los niveles {niveles}.")
    ejes = {}
    for o in oas:
        ejes[o.id_eje] = db.get(EjeTematico, o.id_eje)
    doc = {"version": 1,
           "ejes": [{"nombre": e.nombre, "nivel": e.nivel, "asignatura": e.asignatura, "descripcion": e.descripcion} for e in ejes.values()],
           "oas": [{"codigo": o.codigo, "descripcion": o.descripcion, "nivel": o.nivel, "asignatura": o.asignatura,
                    "eje": {"nombre": ejes[o.id_eje].nombre, "nivel": ejes[o.id_eje].nivel},
                    "nombre_sencillo": o.nombre_sencillo, "explicacion_sencilla": o.explicacion_sencilla} for o in oas]}
    with open(a.archivo, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f"Exportados {len(doc['ejes'])} ejes y {len(oas)} OA de {', '.join(niveles)} a {a.archivo}.")


def oas_cargar(db, a):
    doc = leer_json(a.archivo)
    ejes_nuevos = oas_nuevos = 0
    por_eje = {}
    for e in doc["ejes"]:
        existente = db.execute(select(EjeTematico).where(EjeTematico.nombre == e["nombre"], EjeTematico.nivel == e.get("nivel"))).scalars().first()
        if not existente:
            existente = sp.crear_eje(db, e)
            ejes_nuevos += 1
        por_eje[(e["nombre"], e.get("nivel"))] = existente.id_eje
    for o in doc["oas"]:
        if db.execute(select(ObjetivoAprendizaje).where(ObjetivoAprendizaje.codigo == o["codigo"], ObjetivoAprendizaje.nivel == o.get("nivel"))).first():
            continue
        id_eje = por_eje.get((o["eje"]["nombre"], o["eje"].get("nivel")))
        if id_eje is None:
            salir(f"El OA {o['codigo']} ({o.get('nivel')}) apunta a un eje que no está en el archivo.")
        try:
            sp.crear_oa(db, dict(o, id_eje=id_eje))
        except HTTPException as err:
            salir(err.detail)
        oas_nuevos += 1
    db.commit()
    print(f"Ejes nuevos: {ejes_nuevos} · OA nuevos: {oas_nuevos} (los que ya estaban se omiten).")


# ---------------------------------------------------------------- exportar / importar
def _pregunta_a_dict(db, p: Pregunta) -> dict:
    return sp.pregunta_a_dict(db, p)


def exportar(db, a):
    ids = [int(x) for x in a.actividades.split(",")] if a.actividades else \
        list(db.execute(select(Actividad.id_actividad).order_by(Actividad.id_actividad)).scalars())
    paquete = {"version": 1, "actividades": []}
    for ida in ids:
        act = evaluacion_repository.get_actividad(db, ida)
        if not act:
            salir(f"No existe la actividad {ida}.")
        pregs = [ap.pregunta for ap in sorted(act.preguntas_asociadas, key=lambda x: x.orden)]
        item = {"nombre": act.nombre, "descripcion": act.descripcion, "tiempo_limite": act.tiempo_limite,
                "max_intentos": act.max_intentos, "preguntas": [_pregunta_a_dict(db, p) for p in pregs]}
        if not a.sin_contextualizaciones:
            ctxs = []
            for idx, p in enumerate(pregs):
                todas = db.execute(select(Contextualizacion).where(Contextualizacion.id_actividad == ida,
                                                                   Contextualizacion.id_pregunta == p.id_pregunta)
                                   .order_by(Contextualizacion.id_sesion.is_(None), Contextualizacion.id_sesion)).scalars().all()
                vistas, filas = set(), []     # una sola copia por (categoría, tipo): la de la primera sala que la tenga
                for c in todas:
                    if (c.id_categoria, c.tipo_detalle) not in vistas:
                        vistas.add((c.id_categoria, c.tipo_detalle))
                        filas.append(c)
                orden_alt = {x.id_alternativa: x.orden for x in p.alternativas_asociadas}
                for c in filas:
                    cat = db.get(CategoriaInteres, c.id_categoria) if c.id_categoria else None
                    ctxs.append({"pregunta": idx, "categoria": cat.nombre if cat else None, "tipo_detalle": c.tipo_detalle,
                                 "pregunta_ctx": c.pregunta_ctx, "estado": c.estado, "motivo_rechazo": c.motivo_rechazo,
                                 "es_contextualizable": c.es_contextualizable, "modelo_usado": c.modelo_usado,
                                 "meta_evaluacion": c.meta_evaluacion,
                                 "alternativas": [{"orden": orden_alt.get(x.id_alternativa), "texto_ctx": x.texto_ctx,
                                                   "orden_ctx": x.orden} for x in c.alternativas_ctx]})
            item["contextualizaciones"] = ctxs
        paquete["actividades"].append(item)
    with open(a.archivo, "w", encoding="utf-8") as f:
        json.dump(paquete, f, ensure_ascii=False, indent=1, default=str)
    n = sum(len(x["preguntas"]) for x in paquete["actividades"])
    print(f"Exportadas {len(ids)} actividades y {n} preguntas a {a.archivo} (sin estudiantes ni resultados).")


def importar(db, a):
    doc = usuario_por_numero(db, a.docente).id_usuario
    paquete = leer_json(a.archivo)
    for item in paquete["actividades"]:
        ya = db.execute(select(Actividad).where(Actividad.nombre == item["nombre"])).scalars().first()
        if ya:
            print(f"  omitida «{item['nombre']}»: ya existe (id {ya.id_actividad}).")
            continue
        pregs = []
        for p in item["preguntas"]:
            pregs.append(_crear_pregunta(db, p, doc))
        act = Actividad(nombre=item["nombre"], descripcion=item.get("descripcion"), tiempo_limite=item.get("tiempo_limite"),
                        max_intentos=item.get("max_intentos"), creada_por=doc)
        db.add(act)
        db.flush()
        for orden, p in enumerate(pregs, start=1):
            db.add(ActividadPregunta(id_actividad=act.id_actividad, id_pregunta=p.id_pregunta, orden=orden))
        nctx = 0
        for c in item.get("contextualizaciones", []):
            cat = None
            if c["categoria"]:
                cat = db.execute(select(CategoriaInteres).where(CategoriaInteres.nombre == c["categoria"])).scalar_one_or_none()
                if not cat:
                    continue  # la categoría no existe aquí: cárgala con «intereses cargar» y vuelve a importar
            preg = pregs[c["pregunta"]]
            ctx = Contextualizacion(id_actividad=act.id_actividad, id_pregunta=preg.id_pregunta,
                                    id_categoria=cat.id_categoria if cat else None, tipo_detalle=c["tipo_detalle"],
                                    pregunta_ctx=c["pregunta_ctx"], estado=c["estado"], motivo_rechazo=c.get("motivo_rechazo"),
                                    es_contextualizable=c["es_contextualizable"], modelo_usado=c.get("modelo_usado"),
                                    meta_evaluacion=c.get("meta_evaluacion"))
            db.add(ctx)
            db.flush()
            por_orden = {x.orden: x.id_alternativa for x in preg.alternativas_asociadas}
            for alt in c["alternativas"]:
                if alt["orden"] in por_orden:
                    db.add(ContextualizacionAlternativa(id_contextualizacion=ctx.id_contextualizacion,
                                                        id_alternativa=por_orden[alt["orden"]],
                                                        texto_ctx=alt["texto_ctx"], orden=alt["orden_ctx"]))
            nctx += 1
        db.commit()
        print(f"  «{item['nombre']}»: actividad {act.id_actividad}, {len(pregs)} preguntas, {nctx} contextualizaciones.")


def main_():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="grupo", required=True)

    c = sub.add_parser("curso").add_subparsers(dest="accion", required=True)
    x = c.add_parser("crear")
    x.add_argument("--nombre", required=True); x.add_argument("--anio", type=int, required=True)
    x.add_argument("--institucion"); x.add_argument("--ciudad"); x.add_argument("--docente")
    x.set_defaults(fn=curso_crear)
    x = c.add_parser("matricular")
    x.add_argument("--curso-anio", type=int, required=True); x.add_argument("--csv", required=True)
    x.set_defaults(fn=curso_matricular)

    i = sub.add_parser("intereses").add_subparsers(dest="accion", required=True)
    x = i.add_parser("cargar"); x.add_argument("archivo"); x.set_defaults(fn=intereses_cargar)
    x = i.add_parser("asignar"); x.add_argument("csv"); x.set_defaults(fn=intereses_asignar)

    p = sub.add_parser("preguntas").add_subparsers(dest="accion", required=True)
    x = p.add_parser("cargar"); x.add_argument("archivo"); x.add_argument("--docente", required=True)
    x.set_defaults(fn=preguntas_cargar)

    ac = sub.add_parser("actividad").add_subparsers(dest="accion", required=True)
    x = ac.add_parser("crear")
    x.add_argument("--nombre", required=True); x.add_argument("--docente", required=True)
    x.add_argument("--preguntas", required=True); x.add_argument("--descripcion")
    x.add_argument("--tiempo", type=int); x.add_argument("--max-intentos", type=int)
    x.set_defaults(fn=actividad_crear)

    se = sub.add_parser("sesion").add_subparsers(dest="accion", required=True)
    x = se.add_parser("crear")
    x.add_argument("--actividad", type=int, required=True); x.add_argument("--curso-anio", type=int, required=True)
    x.add_argument("--docente", required=True); x.add_argument("--inicio"); x.add_argument("--fin")
    x.add_argument("--ahora", type=float, help="Activa la sala desde ya por estas horas.")
    x.add_argument("--grupo")
    x.add_argument("--si-no-existe", action="store_true", help="No crea la sala si ya hay una de esa actividad en ese curso (para repetir cargas).")
    x.set_defaults(fn=sesion_crear)

    o = sub.add_parser("oas").add_subparsers(dest="accion", required=True)
    x = o.add_parser("exportar"); x.add_argument("archivo"); x.add_argument("--niveles", required=True); x.set_defaults(fn=oas_exportar)
    x = o.add_parser("cargar"); x.add_argument("archivo"); x.set_defaults(fn=oas_cargar)

    x = sub.add_parser("exportar"); x.add_argument("archivo"); x.add_argument("--actividades")
    x.add_argument("--sin-contextualizaciones", action="store_true"); x.set_defaults(fn=exportar, grupo="exportar")
    x = sub.add_parser("importar"); x.add_argument("archivo"); x.add_argument("--docente", required=True)
    x.set_defaults(fn=importar)

    args = ap.parse_args()
    db = SessionLocal()
    try:
        args.fn(db, args)
    except SystemExit:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main_()
