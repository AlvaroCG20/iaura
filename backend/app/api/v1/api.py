# app/api/v1/api.py
from fastapi import APIRouter, Depends

from app.modules.auth.router import router as auth_router
from app.modules.alumno.router import router as alumno_router
from app.modules.docente.router import router as docente_router
from app.modules.evaluacion.router_juego import router as juego_router
from app.modules.evaluacion.router_preparacion import router as preparacion_router
from app.modules.analytics.router import router as analytics_router
from app.modules.ia.router import router as ia_router
from app.modules.refuerzo.router import router as refuerzo_router, router_docente as refuerzo_docente_router
from app.modules.reportes.router import router as reportes_router
from app.modules.admin.router import router as admin_router
from app.modules.admin.router_gestion import router as admin_gestion_router
from app.modules.admin.router_contenido import router as admin_contenido_router
from app.modules.admin.router_operacion import router as admin_operacion_router
from app.modules.admin.router_motivacion import router as admin_motivacion_router
from app.modules.admin.router_ingresos import router as admin_ingresos_router
from app.modules.calificaciones.router import router as calificaciones_router
from app.modules.docente.router_papel import router as docente_papel_router

from app.shared.proteccion import exigir_clave_admin

api_router = APIRouter()



# Autenticación: login, me, set-password
api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])

# Endpoints del alumno
api_router.include_router(alumno_router, prefix="/alumno", tags=["Alumno"])

# Endpoints del docente
api_router.include_router(docente_router, prefix="/docente", tags=["Docente"])
api_router.include_router(calificaciones_router, prefix="/docente")
api_router.include_router(docente_papel_router, prefix="/docente")

# Endpoints de preparación de actividad (uso docente): preguntas,
# actividades, sesiones y asignación de estudiantes.
api_router.include_router(preparacion_router, tags=["Preparación"], dependencies=[Depends(exigir_clave_admin)])

# Endpoints del juego (uso del estudiante): login y obtención de preguntas.
api_router.include_router(juego_router, prefix="/juego", tags=["Juego"])

# Endpoints de analítica y retroalimentación para estudiante y docente
api_router.include_router(analytics_router)

# Endpoints de Inteligencia Artificial y Contextualización adaptativa
api_router.include_router(ia_router)

# Actividades de refuerzo que el estudiante genera con IA a pedido, y su resumen para el docente
api_router.include_router(refuerzo_router, prefix="/alumno")
api_router.include_router(refuerzo_docente_router, prefix="/docente")

# Reportes descargables del docente (PDF y Excel)
api_router.include_router(reportes_router, prefix="/docente/reportes", tags=["Reportes"])

# Panel de administración (solo administradores)
api_router.include_router(admin_router, prefix="/admin", tags=["Admin"])
api_router.include_router(admin_gestion_router, prefix="/admin", tags=["Admin"])
api_router.include_router(admin_contenido_router, prefix="/admin", tags=["Admin"])
api_router.include_router(admin_operacion_router, prefix="/admin", tags=["Admin"])
api_router.include_router(admin_motivacion_router, prefix="/admin", tags=["Admin"])
api_router.include_router(admin_ingresos_router, prefix="/admin", tags=["Admin"])
