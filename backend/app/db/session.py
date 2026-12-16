# Gestión de la sesión de base de datos (engine, SessionLocal)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# Crear el motor de la base de datos
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# Crear una fábrica de sesiones
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
