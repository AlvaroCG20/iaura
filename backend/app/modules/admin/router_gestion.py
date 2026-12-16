"""Usuarios, claves, cursos y matrículas del panel de administración (solo administradores)."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.modules.admin import auditoria, servicio_cursos, servicio_plantilla_usuarios as plantilla, servicio_usuarios as su
from app.modules.admin.schemas_gestion import (
    AsignarDocenteIn, ClaveIn, ClaveOut, CursoAdminOut, CursoCrear, CursoDetalleOut, ImportarUsuariosIn,
    ImportarUsuariosOut, MatricularIn, MatricularOut, UsuarioActualizar, UsuarioAdminOut, UsuarioCrear, UsuarioCreado,
)
from app.shared.dependencies import get_db, require_admin

router = APIRouter(dependencies=[Depends(require_admin)])


def _usuario_out(db: Session, id_usuario: int) -> dict:
    u = su.obtener(db, id_usuario)
    for fila in su.listar_usuarios(db, u.numero_estudiante, None, None, None, 5, 0):
        if fila["id_usuario"] == id_usuario:
            return fila
    raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe esa persona.")


# ================================================================= usuarios
@router.get("/usuarios", response_model=list[UsuarioAdminOut])
def listar_usuarios(q: str | None = None, rol: str | None = None, activo: bool | None = None,
                    id_curso_anio: int | None = None, limite: int = 100, offset: int = 0, db: Session = Depends(get_db)):
    return su.listar_usuarios(db, q, rol, activo, id_curso_anio, max(1, min(limite, 500)), max(0, offset))


@router.post("/usuarios", response_model=UsuarioCreado, status_code=status.HTTP_201_CREATED)
def crear_usuario(datos: UsuarioCrear, admin=Depends(require_admin), db: Session = Depends(get_db)):
    clave = su.validar_clave(datos.clave) if datos.clave else su.clave_aleatoria()
    u = su.crear_usuario(db, datos.numero_estudiante, datos.nombre_usuario, datos.rol, clave, datos.email)
    if u is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una persona con ese número.")
    if datos.id_curso_anio:
        su.matricular(db, datos.id_curso_anio, u)
    auditoria.registrar(db, admin, "usuario_creado", f"{u.numero_estudiante} ({datos.rol})")
    db.commit()
    return UsuarioCreado(usuario=_usuario_out(db, u.id_usuario), clave=clave)


# La plantilla de estudiantes: se descarga, se llena (número, nombre y curso) y se importa con vista previa.
class ImportarPlantillaEstudiantesIn(BaseModel):
    texto: str
    aplicar: bool = False  # False = solo mostrar qué pasaría (vista previa)
    id_curso_anio: int | None = None  # curso para las filas que no traen uno


@router.get("/usuarios/plantilla")
def descargar_plantilla_estudiantes():
    return Response(content=plantilla.plantilla_csv().encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="plantilla-estudiantes.csv"'})


@router.post("/usuarios/importar-plantilla")
def importar_plantilla_estudiantes(datos: ImportarPlantillaEstudiantesIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    res = plantilla.importar_plantilla(db, datos.texto, datos.aplicar, datos.id_curso_anio)
    if datos.aplicar:
        auditoria.registrar(db, admin, "plantilla_estudiantes_importada", None, res["resumen"])   # nunca las claves
    db.commit()
    return res


@router.post("/usuarios/importar", response_model=ImportarUsuariosOut)
def importar_usuarios(datos: ImportarUsuariosIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    if datos.rol not in su.ROLES_VALIDOS:
        raise HTTPException(422, "El rol debe ser Docente o Alumno.")
    res = su.importar_lista(db, datos.texto, datos.rol, datos.id_curso_anio)
    auditoria.registrar(db, admin, "usuarios_importados", datos.rol,
                        {"creados": len(res["creados"]), "existentes": len(res["existentes"]),
                         "errores": len(res["errores"]), "id_curso_anio": datos.id_curso_anio})
    db.commit()
    return res


@router.patch("/usuarios/{id_usuario}", response_model=UsuarioAdminOut)
def actualizar_usuario(id_usuario: int, datos: UsuarioActualizar, admin=Depends(require_admin), db: Session = Depends(get_db)):
    u = su.obtener(db, id_usuario)
    if u.id_usuario == admin.id_usuario and (datos.activo is False or datos.es_admin is False):
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "No puedes quitarte a ti mismo el acceso de administrador ni desactivarte.")
    if datos.es_admin is True and (not u.rol or u.rol.nombre != "Docente"):
        raise HTTPException(422, "Solo un docente puede ser administrador.")
    cambios = {}
    for campo in ("nombre_usuario", "email", "activo", "es_admin", "puede_usar_ia"):
        valor = getattr(datos, campo)
        if valor is None or getattr(u, campo) == valor:
            continue
        if campo == "nombre_usuario" and not valor.strip():
            raise HTTPException(422, "El nombre no puede quedar vacío.")
        setattr(u, campo, valor.strip() if isinstance(valor, str) else valor)
        cambios[campo] = valor
    if cambios:
        auditoria.registrar(db, admin, "usuario_actualizado", u.numero_estudiante, cambios)
    db.commit()
    return _usuario_out(db, id_usuario)


@router.post("/usuarios/{id_usuario}/clave", response_model=ClaveOut)
def cambiar_clave(id_usuario: int, datos: ClaveIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    """Pone una clave nueva (la que indiques o una aleatoria). Se muestra una sola vez."""
    u = su.obtener(db, id_usuario)
    clave = su.cambiar_clave(db, u, datos.clave)
    auditoria.registrar(db, admin, "clave_cambiada", u.numero_estudiante)  # nunca se guarda la clave
    db.commit()
    return ClaveOut(clave=clave)


# ================================================================= cursos
@router.get("/cursos", response_model=list[CursoAdminOut])
def listar_cursos(db: Session = Depends(get_db)):
    return servicio_cursos.listar_cursos(db)


@router.post("/cursos", response_model=CursoDetalleOut, status_code=status.HTTP_201_CREATED)
def crear_curso(datos: CursoCrear, admin=Depends(require_admin), db: Session = Depends(get_db)):
    ca = servicio_cursos.crear_curso(db, datos.nombre, datos.anio, datos.institucion, datos.ciudad, datos.id_docente)
    auditoria.registrar(db, admin, "curso_creado", f"{datos.nombre.strip()} {datos.anio}")
    db.commit()
    return servicio_cursos.detalle_curso(db, ca.id_curso_anio)


@router.get("/cursos/{id_curso_anio}", response_model=CursoDetalleOut)
def detalle_curso(id_curso_anio: int, db: Session = Depends(get_db)):
    return servicio_cursos.detalle_curso(db, id_curso_anio)


@router.post("/cursos/{id_curso_anio}/matriculas", response_model=MatricularOut)
def matricular(id_curso_anio: int, datos: MatricularIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    servicio_cursos.obtener_curso(db, id_curso_anio)
    nuevos = sin_cambios = 0
    no_encontrados = []
    for numero in datos.numeros:
        u = su.obtener_por_numero(db, numero)
        if not u:
            no_encontrados.append(numero.strip())
        elif su.matricular(db, id_curso_anio, u):
            nuevos += 1
        else:
            sin_cambios += 1
    auditoria.registrar(db, admin, "matriculas_agregadas", f"curso {id_curso_anio}", {"nuevas": nuevos})
    db.commit()
    return MatricularOut(matriculados=nuevos, sin_cambios=sin_cambios, no_encontrados=no_encontrados)


@router.delete("/cursos/{id_curso_anio}/matriculas/{id_usuario}", status_code=status.HTTP_204_NO_CONTENT)
def desmatricular(id_curso_anio: int, id_usuario: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    """Saca a alguien del curso (la matrícula queda inactiva; no se pierde su historial)."""
    u = su.obtener(db, id_usuario)
    if su.desmatricular(db, id_curso_anio, u):
        auditoria.registrar(db, admin, "matricula_quitada", f"{u.numero_estudiante} · curso {id_curso_anio}")
    db.commit()


@router.post("/cursos/{id_curso_anio}/docentes", response_model=CursoDetalleOut)
def asignar_docente(id_curso_anio: int, datos: AsignarDocenteIn, admin=Depends(require_admin), db: Session = Depends(get_db)):
    servicio_cursos.obtener_curso(db, id_curso_anio)
    u = su.obtener(db, datos.id_usuario)
    if servicio_cursos.asignar_docente(db, id_curso_anio, u):
        auditoria.registrar(db, admin, "docente_asignado", f"{u.numero_estudiante} · curso {id_curso_anio}")
    db.commit()
    return servicio_cursos.detalle_curso(db, id_curso_anio)


@router.delete("/cursos/{id_curso_anio}/docentes/{id_usuario}", response_model=CursoDetalleOut)
def quitar_docente(id_curso_anio: int, id_usuario: int, admin=Depends(require_admin), db: Session = Depends(get_db)):
    servicio_cursos.obtener_curso(db, id_curso_anio)
    u = su.obtener(db, id_usuario)
    if servicio_cursos.quitar_docente(db, id_curso_anio, u):
        auditoria.registrar(db, admin, "docente_quitado", f"{u.numero_estudiante} · curso {id_curso_anio}")
    db.commit()
    return servicio_cursos.detalle_curso(db, id_curso_anio)
