"""Usuarios, claves y matrículas: lógica compartida por el panel de administración y los scripts de consola."""
import re
import secrets

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.academico.models import Curso, CursoAnio, Matricula
from app.modules.auth.models import Rol, Usuario
from app.shared.security import hash_password
from app.shared.utils import normalizar_numero_estudiante, validate_numero_estudiante

# Sin 0/O, 1/I/l ni 5/S: los niños no las confunden al escribir.
ALFABETO_CLAVE = "ABCDEFGHJKLMNPQRTUVWXYZ2346789"
LARGO_CLAVE = 6
LARGO_MINIMO_CLAVE = 4
ROLES_VALIDOS = ("Docente", "Alumno")


def clave_aleatoria() -> str:
    return "".join(secrets.choice(ALFABETO_CLAVE) for _ in range(LARGO_CLAVE))


def _error(codigo: int, detalle: str) -> HTTPException:
    return HTTPException(codigo, detalle)


def validar_clave(clave: str) -> str:
    if len(clave) < LARGO_MINIMO_CLAVE:
        raise _error(422, f"La clave debe tener al menos {LARGO_MINIMO_CLAVE} caracteres.")
    return clave


def obtener_por_numero(db: Session, numero: str) -> Usuario | None:
    return db.execute(select(Usuario).where(Usuario.numero_estudiante == normalizar_numero_estudiante(numero))).scalar_one_or_none()


def obtener(db: Session, id_usuario: int) -> Usuario:
    usuario = db.get(Usuario, id_usuario)
    if not usuario:
        raise _error(status.HTTP_404_NOT_FOUND, "No existe esa persona.")
    return usuario


def crear_usuario(db: Session, numero: str, nombre: str, rol_nombre: str, clave: str, email: str | None = None) -> Usuario | None:
    """Crea una persona; devuelve `None` si ese número ya existe (no se pisa nada). No confirma la transacción."""
    numero = normalizar_numero_estudiante(numero)
    if not validate_numero_estudiante(numero):
        raise _error(422, f"Número inválido {numero!r}: son solo dígitos (1 a 12).")
    if rol_nombre not in ROLES_VALIDOS:
        raise _error(422, "El rol debe ser Docente o Alumno.")
    if not nombre or not nombre.strip():
        raise _error(422, "Falta el nombre.")
    if obtener_por_numero(db, numero):
        return None
    rol = db.execute(select(Rol).where(Rol.nombre == rol_nombre)).scalar_one()
    usuario = Usuario(numero_estudiante=numero, nombre_usuario=nombre.strip(), email=(email or None),
                      password_hash=hash_password(clave), id_rol=rol.id_rol, activo=True)
    db.add(usuario)
    db.flush()
    return usuario


def cambiar_clave(db: Session, usuario: Usuario, clave: str | None) -> str:
    """Reemplaza la clave (la anterior deja de servir). Devuelve la clave nueva para mostrarla una sola vez."""
    nueva = validar_clave(clave) if clave else clave_aleatoria()
    usuario.password_hash = hash_password(nueva)
    db.flush()
    return nueva


def matricular(db: Session, id_curso_anio: int, usuario: Usuario) -> bool:
    """Matricula (o reactiva la matrícula). Devuelve True si hubo un cambio."""
    if not db.get(CursoAnio, id_curso_anio):
        raise _error(status.HTTP_404_NOT_FOUND, "No existe ese curso.")
    existente = db.execute(select(Matricula).where(Matricula.id_curso_anio == id_curso_anio,
                                                   Matricula.id_usuario == usuario.id_usuario)).scalar_one_or_none()
    if existente:
        if existente.activa:
            return False
        existente.activa = True
        return True
    db.add(Matricula(id_curso_anio=id_curso_anio, id_usuario=usuario.id_usuario, activa=True))
    return True


def desmatricular(db: Session, id_curso_anio: int, usuario: Usuario) -> bool:
    """Marca la matrícula como inactiva (no se borra: así se conserva el historial)."""
    m = db.execute(select(Matricula).where(Matricula.id_curso_anio == id_curso_anio,
                                           Matricula.id_usuario == usuario.id_usuario, Matricula.activa.is_(True))).scalar_one_or_none()
    if not m:
        return False
    m.activa = False
    return True


def listar_usuarios(db: Session, q: str | None, rol: str | None, activo: bool | None, id_curso_anio: int | None,
                    limite: int, offset: int) -> list[dict]:
    stmt = select(Usuario).join(Rol, Rol.id_rol == Usuario.id_rol, isouter=True).order_by(Usuario.nombre_usuario)
    if q:
        patron = f"%{q.strip()}%"
        stmt = stmt.where(or_(Usuario.nombre_usuario.ilike(patron), Usuario.numero_estudiante.ilike(patron)))
    if rol:
        stmt = stmt.where(Rol.nombre == rol)
    if activo is not None:
        stmt = stmt.where(Usuario.activo.is_(activo))
    if id_curso_anio:
        stmt = stmt.where(Usuario.id_usuario.in_(select(Matricula.id_usuario).where(
            Matricula.id_curso_anio == id_curso_anio, Matricula.activa.is_(True))))
    usuarios = db.execute(stmt.limit(limite).offset(offset)).scalars().all()
    ids = [u.id_usuario for u in usuarios]
    cursos: dict[int, list[str]] = {}
    if ids:
        filas = db.execute(select(Matricula.id_usuario, Curso.curso, CursoAnio.anio)
                           .join(CursoAnio, CursoAnio.id_curso_anio == Matricula.id_curso_anio)
                           .join(Curso, Curso.id_curso == CursoAnio.id_curso)
                           .where(Matricula.id_usuario.in_(ids), Matricula.activa.is_(True))).all()
        for idu, nombre, anio in filas:
            cursos.setdefault(idu, []).append(f"{nombre} {anio}")
    return [{"id_usuario": u.id_usuario, "numero_estudiante": u.numero_estudiante, "nombre_usuario": u.nombre_usuario,
             "email": u.email, "rol": u.rol.nombre if u.rol else None, "activo": bool(u.activo),
             "es_admin": bool(u.es_admin), "puede_usar_ia": bool(u.puede_usar_ia), "cursos": cursos.get(u.id_usuario, [])}
            for u in usuarios]


_SEPARADOR = re.compile(r"[;,\t]")


def parsear_lista(texto: str) -> list[tuple[int, str, str]]:
    """Convierte «numero,nombre» (una persona por línea; `,` `;` o tabulación) en (línea, numero, nombre).

    Si la primera línea es un encabezado («numero_estudiante,nombre») se ignora.
    """
    filas = []
    for i, linea in enumerate(texto.splitlines(), start=1):
        if not linea.strip():
            continue
        partes = [p.strip().strip('"') for p in _SEPARADOR.split(linea, maxsplit=1)]
        if i == 1 and not re.fullmatch(r"[\d.\- ]+", partes[0]):
            continue
        filas.append((i, partes[0], partes[1] if len(partes) > 1 else ""))
    return filas


def importar_lista(db: Session, texto: str, rol: str, id_curso_anio: int | None) -> dict:
    """Crea varias personas de una vez. Las que ya existen se omiten (y, si se pidió, se matriculan igual)."""
    if id_curso_anio and not db.get(CursoAnio, id_curso_anio):
        raise _error(status.HTTP_404_NOT_FOUND, "No existe ese curso.")
    creados, existentes, errores = [], [], []
    vistos: set[str] = set()
    for linea, numero, nombre in parsear_lista(texto):
        numero_n = normalizar_numero_estudiante(numero)
        if numero_n in vistos:
            errores.append({"linea": linea, "motivo": f"El número {numero_n} está repetido en la lista."})
            continue
        vistos.add(numero_n)
        clave = clave_aleatoria()
        try:
            u = crear_usuario(db, numero_n, nombre, rol, clave)
        except HTTPException as err:
            errores.append({"linea": linea, "motivo": err.detail})
            continue
        if u is None:
            existentes.append(numero_n)
            u = obtener_por_numero(db, numero_n)
        else:
            creados.append({"numero_estudiante": numero_n, "nombre": nombre.strip(), "clave": clave})
        if id_curso_anio and u:
            matricular(db, id_curso_anio, u)
    return {"creados": creados, "existentes": existentes, "errores": errores}
