"""Crea docentes y estudiantes (con su número de estudiante y una contraseña) en una base nueva.

Uso (desde backend/, con el .env del servidor):
    python -m scripts.crear_usuarios docente 21279613 "Nombre Apellido" [--clave MiClave]
    python -m scripts.crear_usuarios admin 21279613 [--quitar]            (da o quita el permiso de administrador a un docente)
    python -m scripts.crear_usuarios clave 9001 [--clave NuevaClave]      (cambia la clave de alguien que ya existe)
    python -m scripts.crear_usuarios alumnos estudiantes.csv [--salida claves.csv] [--curso-anio ID]

`estudiantes.csv` lleva dos columnas con encabezado: `numero_estudiante,nombre`. Cada estudiante recibe una
contraseña aleatoria fácil de escribir (sin letras que se confunden); el archivo de salida (por defecto
`claves_<fecha>.csv`) tiene las claves para entregarlas y NO debe subirse a ningún lado: el servidor solo guarda
su versión cifrada. Si el número ya existe, esa persona se omite (no se pisa su contraseña).
"""
import argparse
import csv
from datetime import datetime

from fastapi import HTTPException

import main  # noqa: F401  (registra todos los modelos)
from app.db.session import SessionLocal
from app.modules.academico.models import CursoAnio, Matricula
from app.modules.auth.models import Rol, Usuario
from app.modules.admin import servicio_usuarios as su
from app.modules.admin.servicio_usuarios import clave_aleatoria
from app.shared.security import hash_password
from app.shared.utils import normalizar_numero_estudiante

def crear(db, numero: str, nombre: str, rol_nombre: str, clave: str) -> Usuario | None:
    """Crea a la persona (None si ya existía). La lógica es la misma que usa el panel de administración."""
    try:
        return su.crear_usuario(db, numero, nombre, rol_nombre, clave)
    except HTTPException as err:
        raise SystemExit(str(err.detail))


def main_() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="que", required=True)
    d = sub.add_parser("docente")
    d.add_argument("numero")
    d.add_argument("nombre")
    d.add_argument("--clave", default=None, help="Si no se indica, se genera una y se muestra.")
    k = sub.add_parser("clave", help="Cambia la clave de una persona que ya existe.")
    k.add_argument("numero")
    k.add_argument("--clave", default=None, help="Si no se indica, se genera una y se muestra.")
    ad = sub.add_parser("admin", help="Da (o quita con --quitar) el permiso de administrador a un docente que ya existe.")
    ad.add_argument("numero")
    ad.add_argument("--quitar", action="store_true")
    a = sub.add_parser("alumnos")
    a.add_argument("csv")
    a.add_argument("--curso-anio", type=int, default=None, help="Matricula además a cada estudiante en este curso.")
    a.add_argument("--salida", default=f"claves_{datetime.now():%Y%m%d_%H%M%S}.csv")
    args = ap.parse_args()

    db = SessionLocal()
    try:
        if args.que == "admin":
            u = db.query(Usuario).filter(Usuario.numero_estudiante == normalizar_numero_estudiante(args.numero)).first()
            if not u:
                raise SystemExit(f"No existe la persona con número {args.numero!r}.")
            if not u.rol or u.rol.nombre != "Docente":
                raise SystemExit("Solo los docentes pueden ser administradores.")
            u.es_admin = not args.quitar
            db.commit()
            print(f"{u.nombre_usuario} ({u.numero_estudiante}): administrador = {u.es_admin}")
            return
        if args.que == "clave":
            u = db.query(Usuario).filter(Usuario.numero_estudiante == normalizar_numero_estudiante(args.numero)).first()
            if not u:
                raise SystemExit(f"No existe la persona con número {args.numero!r}.")
            clave = args.clave or clave_aleatoria()
            u.password_hash = hash_password(clave)
            db.commit()
            print(f"Clave cambiada para {u.numero_estudiante} ({u.nombre_usuario}): {clave}")
            return
        if args.que == "docente":
            clave = args.clave or clave_aleatoria()
            u = crear(db, args.numero, args.nombre, "Docente", clave)
            db.commit()
            print("Ya existía; no se cambió nada." if u is None else f"Docente creado: id {u.id_usuario}, número {u.numero_estudiante}, clave {clave}")
            if u is not None:
                print(f"Si este docente debe usar la IA, pon IA_DOCENTE_ID={u.id_usuario} en el .env del servidor.")
            return
        if args.curso_anio and not db.get(CursoAnio, args.curso_anio):
            raise SystemExit(f"No existe el curso-año {args.curso_anio}.")
        creados, omitidos = [], []
        with open(args.csv, newline="", encoding="utf-8-sig") as f:
            for fila in csv.DictReader(f):
                clave = clave_aleatoria()
                u = crear(db, fila["numero_estudiante"], fila["nombre"], "Alumno", clave)
                if args.curso_anio:
                    u2 = u or db.query(Usuario).filter(Usuario.numero_estudiante == normalizar_numero_estudiante(fila["numero_estudiante"])).one()
                    if not db.query(Matricula).filter(Matricula.id_curso_anio == args.curso_anio, Matricula.id_usuario == u2.id_usuario).first():
                        db.add(Matricula(id_curso_anio=args.curso_anio, id_usuario=u2.id_usuario, activa=True))
                (omitidos if u is None else creados).append((fila["numero_estudiante"].strip(), fila["nombre"].strip(), clave))
        db.commit()
        with open(args.salida, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["numero_estudiante", "nombre", "clave"])
            w.writerows(creados)
        print(f"Creados: {len(creados)} · omitidos por existir: {len(omitidos)}. Claves en {args.salida} (no la subas a ningún lado).")
    finally:
        db.close()


if __name__ == "__main__":
    main_()
