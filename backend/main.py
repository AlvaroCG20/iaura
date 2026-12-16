# Punto de entrada principal de la aplicación FastAPI.
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

from app.api.v1.api import api_router
from app.core.config import settings

logger = logging.getLogger("taob.analitica")


async def _worker_cerrar_sesiones_vencidas():
    """
    Tarea liviana en segundo plano: cada 60 segundos busca sesiones
    cuya fecha_fin + margen de latencia ya haya pasado y calcula su snapshot.
    """
    from app.db.session import SessionLocal
    from app.modules.analytics import repository as an_repo
    from app.modules.analytics import service as an_service

    while True:
        try:
            await asyncio.sleep(60)
            db = SessionLocal()
            try:
                vencidas = an_repo.listar_sesiones_vencidas_sin_snapshot(
                    db, margen_segundos=an_service.MARGEN_LATENCIA_SEGUNDOS
                )
                for sesion in vencidas:
                    try:
                        an_service.recalcular_snapshot_sesion(db, sesion.id_sesion, forzar=False)
                        logger.info(f"Snapshot calculado automáticamente para sesión vencida {sesion.id_sesion}.")
                        # Al cerrarse la actividad se completan, en segundo plano, los nombres sencillos de sus temas.
                        from app.modules.ia.glosario import lanzar_nombres_de_sesion
                        lanzar_nombres_de_sesion(sesion.id_sesion, origen='cierre_automatico')
                    except Exception as err:
                        logger.error(f"Error calculando snapshot para sesión {sesion.id_sesion}: {err}")
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error en worker de analítica: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Iniciar worker en background
    task = asyncio.create_task(_worker_cerrar_sesiones_vencidas())
    yield
    # Detener worker al apagar
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


# Inicializar la aplicación FastAPI con ciclo de vida
_produccion = settings.ENTORNO.lower() == "produccion"
app = FastAPI(
    title=settings.PROJECT_NAME,
    # En producción no se publica la documentación interactiva de la API.
    openapi_url=None if _produccion else f"{settings.API_V1_STR}/openapi.json",
    docs_url=None if _produccion else "/docs",
    redoc_url=None if _produccion else "/redoc",
    lifespan=lifespan,
)


# Montar el directorio 'static' para servir las imágenes
# ESTO DEBE IR DESPUÉS DE LA INICIALIZACIÓN DE app = FastAPI()
static_dir = Path(__file__).resolve().parent / "static"
if not static_dir.exists():
    static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


# Configurar CORS (Cross-Origin Resource Sharing)
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Ocurrió un error inesperado en el servidor."},
    )


# Montar el router principal de la API
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Diagnostic RPG Platform API"}

