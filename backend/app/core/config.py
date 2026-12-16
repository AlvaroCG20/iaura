from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    # Configuración del modelo para leer desde un archivo .env
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # «desarrollo» (por defecto) o «produccion». En producción se apagan /docs y los endpoints temporales exigen
    # la clave `ADMIN_API_KEY` en la cabecera X-Admin-Key.
    ENTORNO: str = "desarrollo"
    ADMIN_API_KEY: str | None = None

    # Id del docente que puede usar las funciones de IA (contextualización, recomendaciones, notas con IA).
    # En un servidor nuevo el primer usuario creado tiene id 1: pon aquí el id del docente autorizado.
    IA_DOCENTE_ID: int = 2
    # ¿Exigir el token del juego en /juego/.../finalizar y /juego/actividades/{id}/preguntas? Por defecto solo en
    # producción (None); el juego lo recibe en `data.token_juego` al iniciar sesión y lo envía como «Authorization: Bearer».
    JUEGO_EXIGE_TOKEN: bool | None = None
    JUEGO_TOKEN_HORAS: int = 8

    # Nombre del proyecto
    PROJECT_NAME: str = "Backend IAura"

    # Prefijo de la API
    API_V1_STR: str = "/api/v1"

    # URL de conexión a la base de datos PostgreSQL.
    DATABASE_URL: str

    # Orígenes permitidos para CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:4200", "http://localhost:8080"]

    # Seguridad JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    # Minutos que vive cada token = minutos de INACTIVIDAD antes de cerrar la sesión: mientras la persona está activa
    # el frontend lo renueva (POST /auth/refresh), así que una sesión activa no se corta por este plazo.
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    # Duración máxima de una sesión aunque haya actividad continua: pasado este plazo hay que iniciar sesión de nuevo.
    SESSION_MAX_HOURS: int = 12

    # GitHub Copilot SDK
    COPILOT_GITHUB_TOKEN: str | None = None
    COPILOT_CLI_URL: str | None = None
    COPILOT_MODEL: str = "claude-haiku-5.5"




# Instancia única de la configuración para ser importada en otros módulos
settings = Settings()

