"""Panel de administración: solo para docentes con permiso de administrador (`es_admin`)."""
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.academico.models import CursoAnio
from app.modules.admin.schemas import AuditoriaOut, ResumenAdmin
from app.modules.auth.models import AuditoriaAdmin, Rol, Usuario
from app.modules.evaluacion.models import Actividad, Pregunta, Sesion
from app.shared.dependencies import get_db, require_admin

router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/resumen", response_model=ResumenAdmin)
def resumen(db: Session = Depends(get_db)):
    """Cifras generales para la pantalla de inicio del panel."""
    def contar(modelo, *condiciones) -> int:
        return db.execute(select(func.count()).select_from(modelo).where(*condiciones)).scalar_one()

    por_rol = dict(db.execute(select(Rol.nombre, func.count(Usuario.id_usuario)).join(Usuario, Usuario.id_rol == Rol.id_rol)
                              .where(Usuario.activo.is_(True)).group_by(Rol.nombre)).all())
    ahora = datetime.utcnow()  # las fechas de las salas se guardan en UTC
    return ResumenAdmin(
        docentes=por_rol.get("Docente", 0), estudiantes=por_rol.get("Alumno", 0),
        inactivos=contar(Usuario, Usuario.activo.is_(False)), cursos=contar(CursoAnio),
        preguntas=contar(Pregunta), actividades=contar(Actividad),
        sesiones_activas=contar(Sesion, Sesion.fecha_inicio <= ahora, Sesion.fecha_fin > ahora),
        sesiones_total=contar(Sesion),
    )


@router.get("/auditoria", response_model=list[AuditoriaOut])
def auditoria(limite: int = 50, db: Session = Depends(get_db)):
    """Últimas acciones hechas desde el panel."""
    filas = db.execute(select(AuditoriaAdmin, Usuario.nombre_usuario)
                       .outerjoin(Usuario, Usuario.id_usuario == AuditoriaAdmin.id_usuario)
                       .order_by(AuditoriaAdmin.id.desc()).limit(max(1, min(limite, 200)))).all()
    return [AuditoriaOut(id=a.id, fecha=a.fecha, quien=nombre, accion=a.accion, objetivo=a.objetivo, detalle=a.detalle)
            for a, nombre in filas]
