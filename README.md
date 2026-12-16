# IAura

Plataforma educativa de Matemática para enseñanza media. Reúne un videojuego, una plataforma web, analítica de aprendizaje e inteligencia artificial.

## Qué permite

**Estudiantes**
- Responder actividades mientras exploran un videojuego RPG.
- Ver su logro, lo que deben reforzar y el paso a paso de cada pregunta.
- Practicar con actividades de refuerzo.

**Docentes**
- Ver resultados por curso, objetivo de aprendizaje, estudiante y pregunta.
- Revisar y aprobar preguntas adaptadas a los intereses de sus estudiantes.
- Calificar, descargar reportes en PDF y Excel, y cargar pruebas hechas en papel.

**Administración**
- Gestionar usuarios, cursos, objetivos, preguntas, actividades y salas.

## Uso de inteligencia artificial en el producto

La plataforma usa Claude Haiku, a través de GitHub Copilot CLI, para adaptar enunciados a los intereses de cada estudiante, redactar recomendaciones y generar ejercicios de refuerzo. Los resultados los calculan reglas del sistema; el modelo solo redacta. No recibe nombres ni identificadores, sus salidas se validan y las preguntas adaptadas requieren la aprobación del docente.

## Tecnologías

| Parte | Tecnología |
|---|---|
| Videojuego | GameMaker Studio 2 (no incluido en este repositorio) |
| Web | Angular |
| Servidor | Python y FastAPI |
| Base de datos | PostgreSQL |
| Publicación | Docker Compose y Caddy |

## Estructura

```
backend/    API, reglas de negocio y migraciones
frontend/   plataforma web
deploy/     esquema inicial de la base de datos y configuración del servidor
```

## Cómo ejecutarlo en tu computador

Necesitas Python 3.12 o superior, Node.js 22 y PostgreSQL 16.

**1. Base de datos** (una base vacía llamada `iaura`):

```bash
psql -d iaura -f deploy/baseline/01_esquema.sql
psql -d iaura -f deploy/baseline/02_datos_referencia.sql
```

**2. Servidor:**

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # en Windows: .venv\Scripts\pip
cp .env.example .env                           # completa los valores
.venv/bin/alembic stamp a9c1e3b5d7f9
.venv/bin/alembic upgrade head
.venv/bin/uvicorn main:app --reload
```

**3. Primer usuario** (desde `backend/`):

```bash
PYTHONPATH=. python -m scripts.crear_usuarios docente <numero> "Nombre Apellido"
PYTHONPATH=. python -m scripts.crear_usuarios admin <numero>
```

**4. Web:**

```bash
cd frontend
npm ci
npm start      # http://localhost:4200
```

## Publicarlo en un servidor

Copia `deploy/.env.example` como `.env` en la raíz, completa los valores y ejecuta `docker compose up -d --build`. La primera vez hay que cargar los dos archivos de `deploy/baseline/` en la base de datos y ejecutar `alembic stamp a9c1e3b5d7f9`.
