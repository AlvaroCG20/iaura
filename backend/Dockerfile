# Imagen del backend (FastAPI). Incluye Node.js + la CLI de GitHub Copilot, que usa la IA de la plataforma.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/home/app

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates \
 && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
 && apt-get install -y --no-install-recommends nodejs \
 && npm install -g @github/copilot \
 && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --home-dir /home/app app
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /app/static/preguntas /app/backups && chown -R app:app /app /home/app
USER app

EXPOSE 8000
# Al arrancar se aplican las migraciones pendientes (no hacen nada si la base ya está al día).
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
