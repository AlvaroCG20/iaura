# app/modules/ia/service.py
# Lógica de negocio y orquestación de perfiles, contextualización y asignaciones.
from __future__ import annotations

import logging
from typing import Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.modules.evaluacion.models import ActividadPregunta, Pregunta, Sesion
from app.modules.academico.models import CursoAnio, Matricula
from app.modules.auth.models import Usuario, Rol
from app.modules.auth.repository import ROL_ALUMNO
from app.modules.ia.models import (
    AsignacionContextualizacion,
    CategoriaInteres,
    Contextualizacion,
    ContextualizacionAlternativa,
    DetalleInteres,
    PerfilDetalle,
    PerfilInteres,
    PromptContextualizacion,
    TrabajoContextualizacion,
)
from app.modules.ia.generator import generar_plantilla_par
from app.modules.ia.validator import renderizar_plantilla
from app.modules.ia.allocator import planificar_asignaciones_alumno
from app.modules.analytics.service import es_sesion_activa, es_sesion_cerrada

logger = logging.getLogger(__name__)

GRUPO_EXPERIMENTAL_G3 = "G3"


def exigir_sesion_activa(db: Session, id_sesion: int) -> Sesion:
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")
    if not es_sesion_activa(sesion):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "La sesión no está activa; no se permiten cambios de contextualización.",
        )
    return sesion


def obtener_perfil_estudiante(db: Session, id_usuario: int) -> dict[str, Any]:
    usuario = db.get(Usuario, id_usuario)
    if not usuario:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado.")

    perfiles = list(
        db.execute(
            select(PerfilInteres)
            .where(PerfilInteres.id_usuario == id_usuario)
            .order_by(PerfilInteres.id_perfil)
        ).scalars().all()
    )

    cats_out = []
    for p in perfiles:
        detalles = [
            {
                "id_detalle": pd.detalle.id_detalle,
                "nombre_detalle": pd.detalle.nombre_detalle,
                "tipo_detalle": pd.detalle.tipo_detalle,
                "articulo": pd.detalle.articulo,
                "genero": pd.detalle.genero,
                "favorito": pd.favorito,
                "preferencia": pd.preferencia,
            }
            for pd in p.detalles_asociados
            if pd.detalle
        ]
        cats_out.append({
            "id_categoria": p.id_categoria,
            "nombre_categoria": p.categoria.nombre if p.categoria else "",
            "detalles": detalles,
        })

    return {
        "id_usuario": usuario.id_usuario,
        "nombre_usuario": usuario.nombre_usuario,
        "numero_estudiante": usuario.numero_estudiante,
        "categorias": cats_out,
    }


def _extras_del_gusto(perfil: dict[str, Any], id_categoria: int, id_detalle: int) -> dict[str, str | None]:
    """Favorito y «lo que más le gusta» que el estudiante contestó dentro de ese gusto (para {FAVORITO} y {PREFERENCIA})."""
    for c in perfil.get("categorias", []):
        if c["id_categoria"] != id_categoria:
            continue
        for d in c.get("detalles", []):
            if d["id_detalle"] == id_detalle:
                return {"favorito": d.get("favorito"), "preferencia": d.get("preferencia")}
    return {"favorito": None, "preferencia": None}


def obtener_intereses_de_alumnos_sesion(db: Session, id_sesion: int) -> list[dict[str, Any]]:
    """Retorna los perfiles completos de los alumnos matriculados en la sesión."""
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")

    stmt_alumnos = (
        select(Usuario)
        .join(Matricula, Usuario.id_usuario == Matricula.id_usuario)
        .join(Rol, Usuario.id_rol == Rol.id_rol)
        .where(
            Matricula.id_curso_anio == sesion.id_curso_anio,
            Matricula.activa.is_(True),
            Rol.nombre == ROL_ALUMNO,
        )
        .order_by(Usuario.id_usuario)
    )
    alumnos = list(db.execute(stmt_alumnos).scalars().all())

    perfiles_alumnos = []
    for a in alumnos:
        p_data = obtener_perfil_estudiante(db, a.id_usuario)
        if p_data["categorias"]:
            perfiles_alumnos.append(p_data)
    return perfiles_alumnos


def contextualizar_actividad_para_sesion(db: Session, id_sesion: int, forzar: bool = False) -> dict[str, Any]:
    """
    1. Agrupa los intereses presentes en los alumnos de la sesión.
    2. Identifica los pares necesarios (pregunta, categoria, tipo_detalle).
    3. Genera las plantillas faltantes con Vertex AI y las valida.
    4. Planifica y persiste las asignaciones personalizadas de cada alumno.
    """
    sesion = exigir_sesion_activa(db, id_sesion)
    if not sesion.id_actividad:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La sesión no tiene actividad asociada.")

    actividad = sesion.actividad
    prompt_obj = db.execute(
        select(PromptContextualizacion).where(PromptContextualizacion.activo.is_(True)).order_by(PromptContextualizacion.id_prompt.desc())
    ).scalars().first()
    if not prompt_obj:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "No hay prompt de contextualización activo configurado.")

    # 1. Alumnos y perfiles
    perfiles = obtener_intereses_de_alumnos_sesion(db, id_sesion)
    if not perfiles:
        return {
            "mensaje": "No hay alumnos con intereses cargados en esta sesión.",
            "plantillas_generadas": 0,
            "asignaciones_creadas": 0,
        }

    # Recolectar pares únicos (id_categoria, tipo_detalle) que realmente existen en el grupo
    pares_necesarios: dict[int, set[str]] = {}  # id_categoria -> set(tipo_detalle)
    detalles_por_cat_tipo: dict[tuple[int, str], list[dict[str, Any]]] = {}

    for p in perfiles:
        for c in p["categorias"]:
            id_cat = c["id_categoria"]
            for d in c["detalles"]:
                tipo = d.get("tipo_detalle") or "general"
                pares_necesarios.setdefault(id_cat, set()).add(tipo)
                detalles_por_cat_tipo.setdefault((id_cat, tipo), []).append(d)

    # 2. Generar plantillas para cada pregunta de la actividad x par (categoria, tipo_detalle)
    preguntas_ordenadas = [ap.pregunta for ap in sorted(actividad.preguntas_asociadas, key=lambda x: x.orden)]
    total_generadas = 0

    for preg in preguntas_ordenadas:
        for id_cat, tipos in pares_necesarios.items():
            cat_obj = db.get(CategoriaInteres, id_cat)
            if not cat_obj:
                continue
            for tipo in tipos:
                muestra = detalles_por_cat_tipo.get((id_cat, tipo), [])
                generar_plantilla_par(
                    db=db,
                    id_actividad=actividad.id_actividad,
                    id_sesion=id_sesion,
                    pregunta=preg,
                    categoria=cat_obj,
                    tipo_detalle=tipo,
                    muestra_detalles=muestra,
                    prompt_obj=prompt_obj,
                    forzar=forzar,
                )
                total_generadas += 1

    # 3. Planificar y guardar asignaciones para cada alumno
    asignaciones_totales = regenerar_asignaciones_sesion(db, id_sesion)

    return {
        "mensaje": "Contextualización y asignación completada.",
        "plantillas_procesadas": total_generadas,
        "asignaciones_creadas": asignaciones_totales,
    }


def regenerar_asignaciones_sesion(db: Session, id_sesion: int) -> int:
    """Calcula o recalcula las asignaciones deterministas para todos los alumnos de la sesión."""
    sesion = exigir_sesion_activa(db, id_sesion)
    if not sesion.actividad:
        return 0

    actividad = sesion.actividad
    preguntas_ids = [ap.pregunta.id_pregunta for ap in sorted(actividad.preguntas_asociadas, key=lambda x: x.orden)]

    # Cargar plantillas de la actividad
    ctxs = list(
        db.execute(
            select(Contextualizacion).where(
                Contextualizacion.id_actividad == actividad.id_actividad, Contextualizacion.id_sesion == id_sesion
            )
        ).scalars().all()
    )

    # plantillas_disp: índice genérico por (pregunta, categoria, tipo_detalle)
    # plantillas_especificas: índice por (pregunta, id_detalle) para plantillas a medida de un interés
    plantillas_disp: dict[tuple[int, int, str], Contextualizacion] = {}
    plantillas_especificas: dict[tuple[int, int], Contextualizacion] = {}
    no_contextualizables: set[int] = set()

    for c in ctxs:
        if not c.es_contextualizable and c.estado == "aprobada":
            no_contextualizables.add(c.id_pregunta)
        elif c.estado == "aprobada":
            tipo = c.tipo_detalle or "general"
            if tipo.startswith("esp:"):
                # Plantilla específica exclusiva para un id_detalle concreto
                try:
                    id_det_exclusivo = int(tipo.split(":", 1)[1])
                    plantillas_especificas[(c.id_pregunta, id_det_exclusivo)] = c
                except (ValueError, IndexError):
                    pass
            else:
                plantillas_disp[(c.id_pregunta, c.id_categoria, tipo)] = c


    # Cargar mapa de alternativas originales por pregunta
    alts_orig_por_preg: dict[int, list[dict[str, Any]]] = {}
    for ap in actividad.preguntas_asociadas:
        p = ap.pregunta
        alts_orig_por_preg[p.id_pregunta] = [
            {"id_alternativa": pa.alternativa.id_alternativa, "texto": pa.alternativa.texto, "orden": pa.orden}
            for pa in sorted(p.alternativas_asociadas, key=lambda x: (x.orden is None, x.orden))
        ]

    perfiles = obtener_intereses_de_alumnos_sesion(db, id_sesion)

    # Limpiar asignaciones previas de la sesión
    db.query(AsignacionContextualizacion).filter(AsignacionContextualizacion.id_sesion == id_sesion).delete()
    db.flush()

    total_asig = 0
    for perf in perfiles:
        uid = perf["id_usuario"]
        plan = planificar_asignaciones_alumno(
            id_usuario=uid,
            id_sesion=id_sesion,
            preguntas_ordenadas=preguntas_ids,
            perfil_categorias=perf["categorias"],
            plantillas_disponibles=plantillas_disp,
            preguntas_no_contextualizables=no_contextualizables,
            plantillas_especificas=plantillas_especificas,
        )

        for item in plan:
            preg_obj = db.get(Pregunta, item.id_pregunta)
            if not preg_obj:
                continue

            enunciado_final = preg_obj.enunciado
            alts_finales = list(alts_orig_por_preg.get(item.id_pregunta, []))
            id_ctx = None

            if item.fue_contextualizada and item.id_categoria and item.id_detalle:
                # Buscar primero en específicas (si viene con prefijo esp:)
                tipo = item.tipo_detalle or "general"
                if tipo.startswith("esp:"):
                    ctx_obj = plantillas_especificas.get((item.id_pregunta, item.id_detalle))
                else:
                    clave = (item.id_pregunta, item.id_categoria, tipo)
                    ctx_obj = plantillas_disp.get(clave)

                det_obj = db.get(DetalleInteres, item.id_detalle)
                cat_obj = db.get(CategoriaInteres, item.id_categoria)


                if ctx_obj and det_obj:
                    id_ctx = ctx_obj.id_contextualizacion
                    extras = _extras_del_gusto(perf, item.id_categoria, item.id_detalle)
                    enunciado_final = renderizar_plantilla(
                        ctx_obj.pregunta_ctx,
                        nombre_interes=det_obj.nombre_detalle,
                        articulo=det_obj.articulo,
                        nombre_categoria=cat_obj.nombre if cat_obj else "",
                        **extras,
                    )

                    # Renderizar alternativas plantilla si existen
                    alts_ctx_map = {ca.id_alternativa: ca.texto_ctx for ca in ctx_obj.alternativas_ctx}
                    nuevas_alts = []
                    for ao in alts_finales:
                        ida = ao["id_alternativa"]
                        txt_tpl = alts_ctx_map.get(ida, ao["texto"])
                        txt_rend = renderizar_plantilla(
                            txt_tpl,
                            nombre_interes=det_obj.nombre_detalle,
                            articulo=det_obj.articulo,
                            nombre_categoria=cat_obj.nombre if cat_obj else "",
                            **extras,
                        )
                        nuevas_alts.append({"id_alternativa": ida, "texto": txt_rend, "orden": ao.get("orden")})
                    alts_finales = nuevas_alts

            asig = AsignacionContextualizacion(
                id_sesion=id_sesion,
                id_usuario=uid,
                id_pregunta=item.id_pregunta,
                id_contextualizacion=id_ctx,
                id_categoria=item.id_categoria,
                id_detalle=item.id_detalle,
                fue_contextualizada=item.fue_contextualizada,
                enunciado_renderizado=enunciado_final,
                alternativas_renderizadas=alts_finales,
            )
            db.add(asig)
            total_asig += 1

    db.refresh(sesion)
    exigir_sesion_activa(db, id_sesion)
    db.commit()
    return total_asig


def mapear_contextualizacion_item(db: Session, c: Contextualizacion, mapa_orden: dict[int, int] | None = None) -> dict[str, Any]:
    """Serializa una única Contextualizacion al esquema de salida esperado."""
    if mapa_orden is None and c.actividad:
        mapa_orden = {ap.id_pregunta: ap.orden for ap in c.actividad.preguntas_asociadas}
    elif mapa_orden is None:
        mapa_orden = {}

    det = None
    if c.id_categoria is not None:
        det = db.execute(
            select(DetalleInteres).where(
                DetalleInteres.id_categoria == c.id_categoria,
                DetalleInteres.tipo_detalle == c.tipo_detalle,
            )
        ).scalars().first()

    ejemplo_rend = c.pregunta_ctx
    if det and c.es_contextualizable:
        ejemplo_rend = renderizar_plantilla(
            c.pregunta_ctx,
            nombre_interes=det.nombre_detalle,
            articulo=det.articulo,
            nombre_categoria=c.categoria.nombre if c.categoria else "",
        )

    alts_out = []
    if c.pregunta:
        for alt_rel in sorted(c.pregunta.alternativas_asociadas, key=lambda x: (x.orden is None, x.orden)):
            ida = alt_rel.alternativa.id_alternativa
            txt_orig = alt_rel.alternativa.texto
            c_alt = next((ca for ca in c.alternativas_ctx if ca.id_alternativa == ida), None)
            alts_out.append({
                "id_alternativa": ida,
                "texto_original": txt_orig,
                "texto_ctx": c_alt.texto_ctx if c_alt else txt_orig,
                "orden": alt_rel.orden,
            })

    return {
        "id_contextualizacion": c.id_contextualizacion,
        "id_actividad": c.id_actividad,
        "id_pregunta": c.id_pregunta,
        "numero_pregunta": mapa_orden.get(c.id_pregunta, c.id_pregunta),
        "enunciado_original": c.pregunta.enunciado if c.pregunta else "",
        "id_categoria": c.id_categoria,
        "nombre_categoria": c.categoria.nombre if c.categoria else "",
        "tipo_detalle": c.tipo_detalle,
        "enunciado_plantilla": c.pregunta_ctx,
        "enunciado_ejemplo_renderizado": ejemplo_rend,
        "estado": c.estado,
        "es_contextualizable": c.es_contextualizable,
        "motivo_rechazo": c.motivo_rechazo,
        "modelo_usado": c.modelo_usado,
        "tokens_usados": c.tokens_usados,
        "alternativas": alts_out,
        "fecha_creacion": c.fecha_creacion,
    }


def listar_preguntas_base(db: Session, actividad, ctxs: list[Contextualizacion]) -> list[dict[str, Any]]:
    """Preguntas originales de la actividad, en su orden, con alternativas, OA y cuántas plantillas tiene cada una."""
    from app.modules.evaluacion.models import EjeTematico, ObjetivoAprendizaje, PreguntaOA

    asociadas = sorted(actividad.preguntas_asociadas, key=lambda ap: ap.orden)
    ids = [ap.id_pregunta for ap in asociadas]
    oas_por_pregunta: dict[int, list[dict[str, Any]]] = {i: [] for i in ids}
    if ids:
        filas = db.execute(
            select(PreguntaOA.id_pregunta, ObjetivoAprendizaje.id_oa, ObjetivoAprendizaje.codigo, EjeTematico.nombre)
            .join(ObjetivoAprendizaje, ObjetivoAprendizaje.id_oa == PreguntaOA.id_oa)
            .join(EjeTematico, EjeTematico.id_eje == ObjetivoAprendizaje.id_eje)
            .where(PreguntaOA.id_pregunta.in_(ids))
            .order_by(ObjetivoAprendizaje.id_oa)
        ).all()
        for id_pregunta, id_oa, codigo, eje in filas:
            oas_por_pregunta[id_pregunta].append({"id_oa": id_oa, "codigo": codigo, "eje": eje})

    salida = []
    for ap in asociadas:
        pregunta = ap.pregunta
        alternativas = sorted(pregunta.alternativas_asociadas, key=lambda pa: (pa.orden or 0, pa.id_alternativa))
        propias = [c for c in ctxs if c.id_pregunta == pregunta.id_pregunta]
        salida.append({
            "id_pregunta": pregunta.id_pregunta,
            "numero_pregunta": ap.orden,
            "enunciado": pregunta.enunciado,
            "alternativas": [
                {"id_alternativa": pa.id_alternativa, "texto": pa.alternativa.texto, "es_correcta": bool(pa.es_correcta), "orden": pa.orden}
                for pa in alternativas
            ],
            "oas": oas_por_pregunta[pregunta.id_pregunta],
            "n_plantillas": len(propias),
            "n_aprobadas": sum(1 for c in propias if c.estado == "aprobada"),
        })
    return salida


def listar_contextualizaciones_sesion(db: Session, id_sesion: int) -> dict[str, Any]:
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")
    if not sesion.id_actividad:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La sesión no tiene actividad asociada.")

    actividad = sesion.actividad
    mapa_orden = {ap.id_pregunta: ap.orden for ap in actividad.preguntas_asociadas}

    ctxs = list(
        db.execute(
            select(Contextualizacion)
            .where(Contextualizacion.id_actividad == actividad.id_actividad, Contextualizacion.id_sesion == id_sesion)
            .order_by(Contextualizacion.id_pregunta, Contextualizacion.id_categoria)
        ).scalars().all()
    )

    items_out = [mapear_contextualizacion_item(db, c, mapa_orden) for c in ctxs]

    es_g3 = (sesion.grupo_exp or "").strip().upper() == GRUPO_EXPERIMENTAL_G3

    curso_anio = db.get(CursoAnio, sesion.id_curso_anio)
    return {
        "id_sesion": sesion.id_sesion,
        "id_actividad": sesion.id_actividad,
        "codigo_sesion": sesion.codigo_sesion,
        "nombre_actividad": actividad.nombre,
        "nombre_curso": curso_anio.curso.curso if curso_anio and curso_anio.curso else None,
        "sesion_cerrada": es_sesion_cerrada(sesion),
        "grupo_exp": sesion.grupo_exp,
        "es_grupo_experimental": es_g3,
        "total_plantillas": len(items_out),
        "total_aprobadas": sum(1 for x in items_out if x["estado"] == "aprobada"),
        "total_generadas": sum(1 for x in items_out if x["estado"] == "generada"),
        "total_fallidas": sum(1 for x in items_out if x["estado"] == "fallida"),
        "preguntas_base": listar_preguntas_base(db, actividad, ctxs),
        "plantillas": items_out,
    }



def preguntas_de_estudiante_sesion(db: Session, id_sesion: int, id_usuario: int) -> dict[str, Any]:
    """Preguntas de la actividad tal como las recibe un estudiante, con la misma regla que el juego (`login`):
    solo la sala experimental (G3) entrega la versión contextualizada, y solo en las preguntas que la tienen."""
    sesion = db.get(Sesion, id_sesion)
    if not sesion:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada.")
    if not sesion.id_actividad:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La sesión no tiene actividad asociada.")
    usuario = db.get(Usuario, id_usuario)
    matriculado = db.execute(
        select(Matricula.id_matricula).where(
            Matricula.id_usuario == id_usuario, Matricula.id_curso_anio == sesion.id_curso_anio
        )
    ).first()
    if not usuario or not matriculado:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El estudiante no pertenece al curso de esta sesión.")

    es_g3 = (sesion.grupo_exp or "").strip().upper() == GRUPO_EXPERIMENTAL_G3
    asignaciones = {
        a.id_pregunta: a
        for a in db.execute(
            select(AsignacionContextualizacion).where(
                AsignacionContextualizacion.id_sesion == id_sesion,
                AsignacionContextualizacion.id_usuario == id_usuario,
            )
        ).scalars().all()
    }

    preguntas, disponibles = [], 0
    for ap in sorted(sesion.actividad.preguntas_asociadas, key=lambda x: x.orden):
        pregunta = ap.pregunta
        base = sorted(pregunta.alternativas_asociadas, key=lambda pa: (pa.orden is None, pa.orden, pa.id_alternativa))
        correctas = {pa.id_alternativa: bool(pa.es_correcta) for pa in base}
        asig = asignaciones.get(pregunta.id_pregunta)
        tiene_version = bool(asig and asig.fue_contextualizada and asig.enunciado_renderizado)
        disponibles += 1 if tiene_version else 0
        contextualizada = es_g3 and tiene_version

        if contextualizada and asig.alternativas_renderizadas:
            alternativas = [
                {"id_alternativa": ar["id_alternativa"], "texto": ar["texto"], "es_correcta": correctas.get(ar["id_alternativa"], False), "orden": ar.get("orden")}
                for ar in sorted(asig.alternativas_renderizadas, key=lambda x: (x.get("orden") is None, x.get("orden")))
            ]
        else:
            alternativas = [
                {"id_alternativa": pa.id_alternativa, "texto": pa.alternativa.texto, "es_correcta": bool(pa.es_correcta), "orden": pa.orden}
                for pa in base
            ]
        preguntas.append({
            "id_pregunta": pregunta.id_pregunta,
            "numero_pregunta": ap.orden,
            "contextualizada": contextualizada,
            "categoria": asig.categoria.nombre if contextualizada and asig.categoria else None,
            "interes": asig.detalle.nombre_detalle if contextualizada and asig.detalle else None,
            "enunciado": asig.enunciado_renderizado if contextualizada else pregunta.enunciado,
            "enunciado_original": pregunta.enunciado,
            "alternativas": alternativas,
        })

    return {
        "id_sesion": id_sesion,
        "id_usuario": id_usuario,
        "nombre_usuario": usuario.nombre_usuario,
        "es_grupo_experimental": es_g3,
        "contextualizadas_disponibles": disponibles,
        "preguntas": preguntas,
    }


def copiar_plantillas_del_paquete(db: Session, id_sesion: int) -> int:
    """Copia a la sala nueva las plantillas «sueltas» de su actividad (las traídas por un paquete de contenido, sin sala).

    Cada sala queda con sus propias copias: cambiar o borrar las de una nunca toca las de otra.
    """
    sesion = db.get(Sesion, id_sesion)
    if not sesion or not sesion.id_actividad:
        return 0
    sueltas = db.query(Contextualizacion).filter(
        Contextualizacion.id_actividad == sesion.id_actividad, Contextualizacion.id_sesion.is_(None)
    ).all()
    for c in sueltas:
        nueva = Contextualizacion(
            id_actividad=c.id_actividad, id_sesion=id_sesion, id_pregunta=c.id_pregunta, id_categoria=c.id_categoria,
            tipo_detalle=c.tipo_detalle, pregunta_ctx=c.pregunta_ctx, estado=c.estado, motivo_rechazo=c.motivo_rechazo,
            es_contextualizable=c.es_contextualizable, modelo_usado=c.modelo_usado, tokens_usados=c.tokens_usados,
            meta_evaluacion=c.meta_evaluacion, id_prompt_usado=c.id_prompt_usado,
        )
        db.add(nueva)
        db.flush()
        for alt in c.alternativas_ctx:
            db.add(ContextualizacionAlternativa(id_contextualizacion=nueva.id_contextualizacion,
                                                id_alternativa=alt.id_alternativa, texto_ctx=alt.texto_ctx, orden=alt.orden))
    return len(sueltas)


def eliminar_plantillas_sesion(db: Session, id_sesion: int) -> dict[str, int]:
    """Borra todas las plantillas de esta sala (las de otras salas con la misma actividad no se tocan) y las asignaciones de esta sesión: vuelve al estado inicial.

    Solo con la sesión abierta (en una cerrada las asignaciones son el registro de lo que vio cada estudiante) y sin
    una generación en curso. Se conservan los trabajos y costos de IA ya registrados: son el historial del gasto real.
    """
    sesion = exigir_sesion_activa(db, id_sesion)
    if not sesion.id_actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Actividad no encontrada.")

    generando = db.execute(
        select(TrabajoContextualizacion.id_trabajo).where(
            TrabajoContextualizacion.id_sesion == id_sesion,
            TrabajoContextualizacion.estado == "en_progreso",
        )
    ).first()
    if generando:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Hay una generación en curso. Cancélala antes de eliminar las plantillas.",
        )

    ids_plantillas = select(Contextualizacion.id_contextualizacion).where(
        Contextualizacion.id_sesion == id_sesion
    )
    db.query(ContextualizacionAlternativa).filter(
        ContextualizacionAlternativa.id_contextualizacion.in_(ids_plantillas)
    ).delete(synchronize_session=False)
    asignaciones = db.query(AsignacionContextualizacion).filter(
        AsignacionContextualizacion.id_sesion == id_sesion
    ).delete(synchronize_session=False)
    plantillas = db.query(Contextualizacion).filter(
        Contextualizacion.id_sesion == id_sesion
    ).delete(synchronize_session=False)
    db.commit()
    return {"plantillas": plantillas, "asignaciones": asignaciones}


def aprobar_categoria_lote(db: Session, id_sesion: int, id_categoria: int) -> int:
    sesion = exigir_sesion_activa(db, id_sesion)
    if not sesion.id_actividad:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Actividad no encontrada.")

    plantillas = list(
        db.execute(
            select(Contextualizacion).where(
                Contextualizacion.id_actividad == sesion.id_actividad,
                Contextualizacion.id_sesion == id_sesion,
                Contextualizacion.id_categoria == id_categoria,
                Contextualizacion.estado.in_(["generada", "rechazada", "fallida"]),
            )
        ).scalars().all()
    )

    actualizadas = 0
    for p in plantillas:
        p.estado = "aprobada"
        if p.estado != "fallida":
            p.motivo_rechazo = None
        actualizadas += 1

    db.flush()
    regenerar_asignaciones_sesion(db, id_sesion)
    return actualizadas


def aprobar_plantillas_lote(db: Session, id_sesion: int, ids_contextualizacion: list[int]) -> int:
    """Aprueba varias plantillas en una transacción y recalcula asignaciones una sola vez."""
    sesion = exigir_sesion_activa(db, id_sesion)
    ids_unicos = list(dict.fromkeys(ids_contextualizacion))
    if not ids_unicos:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Selecciona al menos una plantilla.")

    plantillas = list(
        db.execute(
            select(Contextualizacion).where(
                Contextualizacion.id_contextualizacion.in_(ids_unicos),
                Contextualizacion.id_actividad == sesion.id_actividad,
                Contextualizacion.id_sesion == id_sesion,
            )
        ).scalars().all()
    )
    if len(plantillas) != len(ids_unicos):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Una o más plantillas no pertenecen a la sesión seleccionada.",
        )

    actualizadas = 0
    for plantilla in plantillas:
        if plantilla.estado == "aprobada":
            continue
        estado_anterior = plantilla.estado
        plantilla.estado = "aprobada"
        if estado_anterior != "fallida":
            plantilla.motivo_rechazo = None
        actualizadas += 1

    db.flush()
    if actualizadas:
        regenerar_asignaciones_sesion(db, id_sesion)
    return actualizadas


def actualizar_plantilla_individual(
    db: Session,
    id_sesion: int,
    id_contextualizacion: int,
    estado: str | None,
    pregunta_ctx: str | None,
    motivo: str | None,
) -> Contextualizacion:
    sesion = exigir_sesion_activa(db, id_sesion)
    ctx = db.get(Contextualizacion, id_contextualizacion)
    if not ctx:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plantilla no encontrada.")
    if ctx.id_actividad != sesion.id_actividad or ctx.id_sesion != id_sesion:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "La plantilla no pertenece a la sesión seleccionada.",
        )

    if estado:
        if estado not in ("generada", "aprobada", "rechazada", "fallida"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Estado no válido.")
        ctx.estado = estado

    if pregunta_ctx is not None:
        ctx.pregunta_ctx = pregunta_ctx.strip()

    if motivo is not None:
        ctx.motivo_rechazo = motivo.strip()

    db.flush()
    if estado == "aprobada":
        regenerar_asignaciones_sesion(db, id_sesion)
    else:
        db.refresh(sesion)
        exigir_sesion_activa(db, id_sesion)
        db.commit()
    db.refresh(ctx)
    return ctx
