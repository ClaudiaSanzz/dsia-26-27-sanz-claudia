
"""API Flask de COFI."""

import logging
import os

from flask import Flask

from starter.analysis_service import AnalysisService
from starter.recommendation_service import RecommendationService
from starter.ranking_routes import ranking_blueprint

from app.routers.health import create_health_blueprint
from app.routers.analyze import create_analyze_blueprint
from app.routers.recommend import create_recommend_blueprint
from app.routers.cafes import create_cafes_blueprint
from starter.catalog_service import CatalogService
from app.routers.metrics import (
    RequestMetrics,
    create_metrics_blueprint,
    install_log_handler
)
from starter.community_routes import community_blueprint

logging.basicConfig(level=logging.INFO)


class CafeMatchAPI:
    """Gestiona los servicios y endpoints de COFI."""

    def __init__(self, service=None):
        self.app = Flask(__name__)

        # Servicios de la aplicación
        self.service = service
        self.recommendation_service = None
        self.catalog_service = None

        # Métricas y logs recientes para la página de Estado
        self.metrics = RequestMetrics()
        self.log_handler = install_log_handler()

        self.register_routes()

    def get_service(self):
        """Carga el servicio de análisis cuando se necesita."""

        if self.service is None:
            self.service = AnalysisService()

        return self.service

    def get_recommendation_service(self):
        """Carga el recomendador cuando se necesita."""

        if self.recommendation_service is None:
            self.recommendation_service = RecommendationService()

        return self.recommendation_service

    def get_catalog_service(self):
        """Catálogo que reutiliza las reseñas ya cargadas por el recomendador."""

        if self.catalog_service is None:

            def reviews_del_recomendador():
                servicio = self.get_recommendation_service()
                servicio.load_data()
                return servicio.reviews

            self.catalog_service = CatalogService(
                cargar_reviews=reviews_del_recomendador
            )

        return self.catalog_service

    def register_routes(self):
        """Registra los routers de Flask."""

        self.app.register_blueprint(
            create_health_blueprint(self)
        )

        self.app.register_blueprint(
            create_analyze_blueprint(self)
        )

        self.app.register_blueprint(
            create_recommend_blueprint(self)
        )

        self.app.register_blueprint(
            create_cafes_blueprint(self.get_catalog_service)
        )

        self.app.register_blueprint(
            create_metrics_blueprint(
                self, self.metrics, self.log_handler
            )
        )

    # Métodos compatibles con el código anterior
    def health(self):
        return self.app.view_functions["health.health"]()

    def analyze(self):
        return self.app.view_functions["analyze.analyze"]()

    def recommend(self):
        return self.app.view_functions["recommend.recommend"]()


# Aplicación Flask
cafe_api = CafeMatchAPI()
app = cafe_api.app
app.register_blueprint(ranking_blueprint)
app.register_blueprint(community_blueprint)

def main():
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        debug=False
    )


if __name__ == "__main__":
    main()
