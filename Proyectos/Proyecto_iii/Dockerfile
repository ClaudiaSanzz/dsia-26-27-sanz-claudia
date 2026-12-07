# Imagen única de COFI: sirve tanto para la API (Flask + gunicorn) como
# para el dashboard (Streamlit). Lo que cambia es el comando de arranque,
# que se define en docker-compose.yml (o en Render).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MODO_IA=mock \
    PORT=8000

WORKDIR /app

# Primero las dependencias, para aprovechar la caché de Docker
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Después el código, los modelos entrenados y los datos
COPY . .

EXPOSE 8000 8501

# Por defecto arranca la API. Un solo worker para no duplicar en memoria
# el dataset y el modelo; varios hilos para atender peticiones a la vez.
CMD ["sh", "-c", "gunicorn api:app --bind 0.0.0.0:${PORT} --workers 1 --threads 4 --timeout 180"]
