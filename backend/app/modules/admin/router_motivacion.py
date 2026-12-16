"""Cuestionarios de motivación del panel de administración (solo administradores)."""
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.modules.admin import auditoria, servicio_motivacion as sm
from app.shared.dependencies import get_db, require_admin

router = APIRouter(dependencies=[Depends(require_admin)])


class ImportarMotivacionIn(BaseModel):
    texto: str
    aplicar: bool = False
    id_curso_anio: int | None = None  # MMQ
    id_sesion: int | None = None  # KIM


def _ids(texto: str) -> list[int]:
    return [int(x) for x in texto.replace(";", ",").split(",") if x.strip().isdigit()]


@router.get("/motivacion/resultados")
def resultados(salas_papel: str = "", salas_juego: str = "", db: Session = Depends(get_db)):
    """Análisis Papel vs Juego (ids de sala separados por coma). No devuelve nombres."""
    from app.modules.motivacion import resultados as res
    papel, juego = _ids(salas_papel), _ids(salas_juego)
    if not papel or not juego:
        raise HTTPException(422, "Elige al menos una sala de papel y una de juego.")
    return res.analizar(db, papel, juego)


@router.get("/motivacion/exportar")
def exportar(salas_papel: str = "", salas_juego: str = "", con_numero: bool = False, admin=Depends(require_admin), db: Session = Depends(get_db)):
    """Excel con puntajes, ítems y resultados (sin nombres; código de estudiante, o el número si con_numero)."""
    from app.modules.motivacion import exportar as ex
    papel, juego = _ids(salas_papel), _ids(salas_juego)
    if not papel or not juego:
        raise HTTPException(422, "Elige al menos una sala de papel y una de juego.")
    datos = ex.libro(db, papel, juego, con_numero)
    auditoria.registrar(db, admin, "motivacion_exportada", f"salas {papel} / {juego}", {"con_numero": con_numero})
    db.commit()
    return Response(datos, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="motivacion-papel-vs-juego.xlsx"'})


@router.get("/motivacion/{instrumento}/plantilla")
def plantilla(instrumento: str, id_curso_anio: int | None = None, id_sesion: int | None = None, db: Session = Depends(get_db)):
    """CSV con los estudiantes matriculados y una columna por ítem (A1, A2…)."""
    instrumento = instrumento.upper()
    return Response(sm.plantilla_csv(db, instrumento, id_curso_anio, id_sesion), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{instrumento.lower()}-plantilla.csv"'})


@router.post("/motivacion/{instrumento}/importar")
def importar(instrumento: str, datos: ImportarMotivacionIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    """Revisa (aplicar=false) o importa las respuestas de un cuestionario de motivación."""
    instrumento = instrumento.upper()
    r = sm.importar(db, instrumento, datos.texto, datos.aplicar, datos.id_curso_anio, datos.id_sesion, admin.id_usuario)
    if datos.aplicar:
        auditoria.registrar(db, admin, "motivacion_importada", f"{instrumento} curso {datos.id_curso_anio} sala {datos.id_sesion}", r["resumen"])
        db.commit()
    else:
        db.rollback()
    return r
