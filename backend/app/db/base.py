# app/db/base.py
# Punto único de importación de todos los modelos SQLAlchemy.
# Alembic (migrations/env.py) importa este módulo para que
# Base.metadata conozca todas las tablas al hacer autogenerate.
from app.db.base_class import Base  # noqa: F401

from app.modules.auth.models import Rol, Usuario  # noqa: F401
from app.modules.academico.models import (  # noqa: F401
    Institucion,
    Curso,
    CursoAnio,
    DocenteCurso,
    Matricula,
)
from app.modules.evaluacion.models import (  # noqa: F401
    Pregunta,
    Alternativa,
    PreguntaAlternativa,
    Actividad,
    ActividadPregunta,
    Sesion,
    SesionDocente,
    Participacion,
    IntentosPregunta,
    ResultadosPregunta,
    EjeTematico,
    ObjetivoAprendizaje,
    PreguntaEje,
    PreguntaOA,
)
from app.modules.analytics.models import (  # noqa: F401
    SnapshotSesion,
    ResumenEstudiante,
    DesempenoEstudianteEje,
    DesempenoEstudianteOA,
    RespuestaEstudiantePregunta,
    ResumenCurso,
    DesempenoCursoEje,
    DesempenoCursoOA,
    DesempenoCursoPregunta,
)
from app.modules.refuerzo.models import ActividadRefuerzo, EjercicioRefuerzo  # noqa: F401
from app.modules.reportes.models import HistorialReporte  # noqa: F401
from app.modules.motivacion.models import AplicacionMotivacion  # noqa: F401
from app.modules.ia.models import (  # noqa: F401
    CategoriaInteres,
    DetalleInteres,
    PerfilInteres,
    PerfilDetalle,
    PromptContextualizacion,
    Contextualizacion,
    ContextualizacionAlternativa,
    AsignacionContextualizacion,
    TrabajoContextualizacion,
    RegistroCostosActividad,
    TrabajoRecomendaciones,
    RecomendacionIA,
)




from app.modules.calificaciones.models import AjusteCalificacion, EscalaCalificacion  # noqa: F401
from app.modules.auth.models import IngresoUsuario  # noqa: F401
