"""Endpoint de métricas básicas y logs recientes de COFI.

Lo uso desde la página "Estado" del dashboard (línea de Operación):
cuenta peticiones por endpoint, mide latencias, guarda los últimos
logs en memoria y enseña información del modelo y de los datos.
"""

import logging
import os
import time
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, g, jsonify, request
from starter.rutas import ruta_dataset


MAX_LOGS = 50


class MemoryLogHandler(logging.Handler):
    """Guarda en memoria los últimos mensajes de log."""

    def __init__(self, capacity=MAX_LOGS):
        super().__init__(level=logging.INFO)
        self.records = deque(maxlen=capacity)

    def emit(self, record):
        try:
            self.records.append({
                "time": datetime.fromtimestamp(
                    record.created, timezone.utc
                ).isoformat(timespec="seconds"),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage()
            })
        except Exception:
            self.handleError(record)


# Un único handler para toda la aplicación (evita duplicados si
# se crean varias instancias de la API, por ejemplo en los tests)
LOG_HANDLER = MemoryLogHandler()


def install_log_handler():
    """Engancha el handler de memoria al logger raíz una sola vez."""

    root = logging.getLogger()

    if LOG_HANDLER not in root.handlers:
        root.addHandler(LOG_HANDLER)

    if root.level > logging.INFO or root.level == logging.NOTSET:
        root.setLevel(logging.INFO)

    return LOG_HANDLER


class RequestMetrics:
    """Contadores sencillos que viven mientras la API está encendida."""

    def __init__(self):
        self.started_at = time.time()
        self.requests = Counter()
        self.status = Counter()
        self.latency_total = Counter()

    def register(self, endpoint, status_code, latency_ms):
        self.requests[endpoint] += 1
        self.status[str(status_code)] += 1
        self.latency_total[endpoint] += latency_ms

    def summary(self):
        endpoints = {}

        for endpoint, count in self.requests.items():
            endpoints[endpoint] = {
                "requests": count,
                "avg_latency_ms": round(
                    self.latency_total[endpoint] / count, 2
                )
            }

        errors = sum(
            count for code, count in self.status.items()
            if code.startswith("5")
        )

        return {
            "uptime_s": round(time.time() - self.started_at, 1),
            "total_requests": sum(self.requests.values()),
            "errors_5xx": errors,
            "status_codes": dict(self.status),
            "endpoints": endpoints
        }


def file_info(path):
    """Tamaño y fecha de modificación de un fichero."""

    path = Path(path)

    if not path.exists():
        return {"path": str(path), "exists": False}

    stat = path.stat()

    return {
        "path": str(path),
        "exists": True,
        "size_kb": round(stat.st_size / 1024, 1),
        "modified": datetime.fromtimestamp(
            stat.st_mtime, timezone.utc
        ).isoformat(timespec="seconds")
    }


def dataset_path():
    """Misma lógica que RecommendationService para elegir el CSV."""

    try:
        return str(ruta_dataset())
    except FileNotFoundError:
        return None


def model_info(api):
    """Información del modelo sin forzar su carga."""

    info = {
        "type": "LogisticRegression + TfidfVectorizer (sklearn)",
        "model_file": file_info("models/model.joblib"),
        "vectorizer_file": file_info("models/vectorizer.joblib"),
        "loaded": api.service is not None
    }

    # Solo leemos detalles si el modelo ya está cargado en memoria
    if api.service is not None:
        predictor = getattr(api.service, "predictor", None)

        if predictor is not None:
            info["classes"] = [
                str(c) for c in predictor.model.classes_
            ]
            info["vocabulary_size"] = len(
                predictor.vectorizer.vocabulary_
            )

    return info


def create_metrics_blueprint(api, metrics, log_handler):
    """Crea el router de métricas."""

    metrics_bp = Blueprint("metrics", __name__)

    @metrics_bp.before_app_request
    def start_timer():
        g.start_time = time.perf_counter()

    @metrics_bp.after_app_request
    def record_request(response):
        start = getattr(g, "start_time", None)

        # No contamos las consultas a /metrics para no ensuciar
        if start is not None and request.path != "/metrics":
            latency_ms = (time.perf_counter() - start) * 1000
            endpoint = request.url_rule.rule if request.url_rule else request.path

            metrics.register(
                f"{request.method} {endpoint}",
                response.status_code,
                latency_ms
            )

        return response

    @metrics_bp.get("/metrics")
    def get_metrics():
        rankings = file_info("data/rankings.json")

        recommender = api.recommendation_service
        data_loaded = (
            getattr(recommender, "reviews", None) is not None
            and getattr(recommender, "profiles", None) is not None
        )

        return jsonify({
            "service": "cofi-api",
            "ai_mode": os.getenv("MODO_IA", "mock"),
            "requests": metrics.summary(),
            "model": model_info(api),
            "data": {
                "dataset": dataset_path(),
                "loaded": data_loaded,
                "reviews": (
                    int(len(recommender.reviews))
                    if data_loaded else None
                ),
                "cafes": (
                    int(len(recommender.profiles))
                    if data_loaded else None
                ),
                "rankings_file": rankings
            },
            "logs": list(log_handler.records)
        })

    return metrics_bp
