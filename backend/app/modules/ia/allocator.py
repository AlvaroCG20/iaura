# app/modules/ia/allocator.py
# Algoritmo determinista de asignación y rotación equilibrada de intereses por alumno y sesión.
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any


@dataclass
class AsignacionItem:
    id_pregunta: int
    id_categoria: int | None
    id_detalle: int | None
    tipo_detalle: str | None
    fue_contextualizada: bool


def _calcular_seed(id_usuario: int, id_sesion: int) -> int:
    h = hashlib.sha256(f"{id_usuario}:{id_sesion}".encode("utf-8")).hexdigest()
    return int(h[:8], 16)


def planificar_asignaciones_alumno(
    id_usuario: int,
    id_sesion: int,
    preguntas_ordenadas: list[int],
    perfil_categorias: list[dict[str, Any]],  # [{id_categoria, nombre, detalles: [{id_detalle, nombre, tipo, ...}]}]
    plantillas_disponibles: dict[tuple[int, int, str], Any],  # (id_pregunta, id_categoria, tipo_detalle) -> obj
    preguntas_no_contextualizables: set[int],
    tope_saturacion_mono_cat: float = 0.60,
    plantillas_especificas: dict[tuple[int, int], Any] | None = None,  # (id_pregunta, id_detalle) -> obj
) -> list[AsignacionItem]:
    """
    Asigna a cada pregunta del alumno una plantilla y un detalle específico, cumpliendo:
    1. Preguntas no contextualizables quedan originales.
    2. Reparto equilibrado entre sus categorías (1..3).
    3. Si tiene solo 1 categoría, no supera el tope del 60% (el resto queda original).
    4. Rotación de detalles dentro de la misma categoría (evita repetir el mismo dos veces seguidas).
    5. Alternancia de categorías para no tener rachas de la misma temática.
    6. Determinismo estricto dado (id_usuario, id_sesion).
    """
    total_preguntas = len(preguntas_ordenadas)
    if plantillas_especificas is None:
        plantillas_especificas = {}
    if not perfil_categorias:
        # Sin perfil: todo original
        return [
            AsignacionItem(
                id_pregunta=p,
                id_categoria=None,
                id_detalle=None,
                tipo_detalle=None,
                fue_contextualizada=False,
            )
            for p in preguntas_ordenadas
        ]

    # Identificar cuáles preguntas son candidatas a contextualizar
    candidatas = [p for p in preguntas_ordenadas if p not in preguntas_no_contextualizables]
    total_candidatas = len(candidatas)

    # Definir cupo máximo a contextualizar
    n_cats = len(perfil_categorias)
    if n_cats == 1:
        cupo_max = int(total_candidatas * tope_saturacion_mono_cat)
    else:
        cupo_max = total_candidatas

    # Repartir cupos equitativamente entre las categorías del alumno
    # Ejemplo con 3 categorías y 12 candidatas: 4, 4, 4
    cupos: dict[int, int] = {}
    base = cupo_max // n_cats
    resto = cupo_max % n_cats
    for idx, c in enumerate(perfil_categorias):
        cupos[c["id_categoria"]] = base + (1 if idx < resto else 0)

    # Trackers de rotación de detalles por categoría
    cursor_detalle: dict[int, int] = {c["id_categoria"]: 0 for c in perfil_categorias}

    # Asignación pregunta por pregunta buscando alternancia
    resultado: list[AsignacionItem] = []
    ultima_cat_usada: int | None = None
    contextualizadas_hechas = 0

    seed = _calcular_seed(id_usuario, id_sesion)

    for p in preguntas_ordenadas:
        if p in preguntas_no_contextualizables or contextualizadas_hechas >= cupo_max:
            resultado.append(
                AsignacionItem(
                    id_pregunta=p,
                    id_categoria=None,
                    id_detalle=None,
                    tipo_detalle=None,
                    fue_contextualizada=False,
                )
            )
            continue

        # Ordenar categorías para elegir: priorizar las que tengan cupo y sean distintas de la anterior
        cats_disponibles = [c for c in perfil_categorias if cupos[c["id_categoria"]] > 0]
        if not cats_disponibles:
            resultado.append(
                AsignacionItem(
                    id_pregunta=p,
                    id_categoria=None,
                    id_detalle=None,
                    tipo_detalle=None,
                    fue_contextualizada=False,
                )
            )
            continue

        # Preferir distinta de la última usada
        cats_disponibles.sort(
            key=lambda c: (
                c["id_categoria"] == ultima_cat_usada,  # False (0) primero, True (1) al final
                -cupos[c["id_categoria"]],               # Mayor cupo restante primero
            )
        )

        asignado = False
        for cat in cats_disponibles:
            id_cat = cat["id_categoria"]
            detalles = cat.get("detalles", [])
            if not detalles:
                continue

            # Buscar un detalle cuya plantilla exista y esté disponible
            # Probamos rotando desde cursor_detalle
            n_det = len(detalles)
            start_idx = cursor_detalle[id_cat]

            for offset in range(n_det):
                det_idx = (start_idx + offset) % n_det
                det = detalles[det_idx]
                tipo_det = det.get("tipo_detalle") or det.get("tipo")

                # 1. Prioridad: ¿Existe plantilla ESPECÍFICA hecha a la medida de este detalle?
                clave_esp = (p, det["id_detalle"])
                tipo_especifico = f"esp:{det['id_detalle']}"
                if clave_esp in plantillas_especificas:
                    resultado.append(
                        AsignacionItem(
                            id_pregunta=p,
                            id_categoria=id_cat,
                            id_detalle=det["id_detalle"],
                            tipo_detalle=tipo_especifico,
                            fue_contextualizada=True,
                        )
                    )
                    cupos[id_cat] -= 1
                    cursor_detalle[id_cat] = (det_idx + 1) % n_det
                    ultima_cat_usada = id_cat
                    contextualizadas_hechas += 1
                    asignado = True
                    break

                # 2. Si no, verificar si existe plantilla genérica aprobada para (p, id_cat, tipo_det)
                clave_gen = (p, id_cat, tipo_det)
                if clave_gen in plantillas_disponibles:
                    resultado.append(
                        AsignacionItem(
                            id_pregunta=p,
                            id_categoria=id_cat,
                            id_detalle=det["id_detalle"],
                            tipo_detalle=tipo_det,
                            fue_contextualizada=True,
                        )
                    )
                    cupos[id_cat] -= 1
                    cursor_detalle[id_cat] = (det_idx + 1) % n_det
                    ultima_cat_usada = id_cat
                    contextualizadas_hechas += 1
                    asignado = True
                    break


            if asignado:
                break

        if not asignado:
            # Fallback a original
            resultado.append(
                AsignacionItem(
                    id_pregunta=p,
                    id_categoria=None,
                    id_detalle=None,
                    tipo_detalle=None,
                    fue_contextualizada=False,
                )
            )

    return resultado


def dry_run_allocator(
    id_usuario: int,
    id_sesion: int,
    preguntas_ordenadas: list[int],
    perfil_categorias: list[dict[str, Any]],
    plantillas_disponibles: dict[tuple[int, int, str], Any],
    preguntas_no_contextualizables: set[int],
    tope_saturacion_mono_cat: float = 0.60,
    plantillas_especificas: dict[tuple[int, int], Any] | None = None,
) -> set[tuple[int, int, str]]:
    """
    Dry-run del allocator: simula la asignación SIN crear registros,
    retorna el conjunto exacto de (id_pregunta, id_categoria, tipo_detalle)
    que el allocator necesitaría para esta sesión.
    """
    if not perfil_categorias:
        return set()

    # El reparto real solo puede elegir plantillas existentes. Para planificar las
    # que hay que crear, simulamos que toda combinación genérica del perfil existe.
    # Así se conserva exactamente la misma rotación, cupos y topes del asignador.
    plantillas_virtuales = dict(plantillas_disponibles)
    for id_pregunta in preguntas_ordenadas:
        for categoria in perfil_categorias:
            for detalle in categoria.get("detalles", []):
                tipo_detalle = detalle.get("tipo_detalle") or detalle.get("tipo")
                if tipo_detalle:
                    plantillas_virtuales.setdefault(
                        (id_pregunta, categoria["id_categoria"], tipo_detalle),
                        True,
                    )

    plan = planificar_asignaciones_alumno(
        id_usuario=id_usuario,
        id_sesion=id_sesion,
        preguntas_ordenadas=preguntas_ordenadas,
        perfil_categorias=perfil_categorias,
        plantillas_disponibles=plantillas_virtuales,
        preguntas_no_contextualizables=preguntas_no_contextualizables,
        tope_saturacion_mono_cat=tope_saturacion_mono_cat,
        plantillas_especificas=plantillas_especificas,
    )
    return {
        (item.id_pregunta, item.id_categoria, item.tipo_detalle)
        for item in plan
        if item.fue_contextualizada
        and item.id_categoria is not None
        and item.tipo_detalle is not None
        and not item.tipo_detalle.startswith("esp:")
    }
