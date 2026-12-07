"""Router del catálogo de cafeterías (GET /cafes y GET /cafes/<id>)."""

import logging

from flask import Blueprint, jsonify, request

from starter.catalog_service import get_catalog_service


logger = logging.getLogger(__name__)


def create_cafes_blueprint(service_factory=get_catalog_service):
    """Crea el router del catálogo."""

    blueprint = Blueprint("cafes", __name__)

    @blueprint.get("/cafes")
    def listar_cafes():
        busqueda = request.args.get("q", "")

        try:
            cafes = service_factory().catalogo(busqueda)
        except FileNotFoundError as error:
            logger.error("catalogo_sin_datos: %s", error)
            return jsonify({"error": "No hay dataset disponible"}), 503

        logger.info("catalogo_ok total=%s q=%r", len(cafes), busqueda)

        return jsonify({"total": len(cafes), "cafes": cafes})

    @blueprint.get("/cafes/<item_id>")
    def ficha_cafe(item_id):
        try:
            ficha = service_factory().ficha(item_id)
        except FileNotFoundError as error:
            logger.error("ficha_sin_datos: %s", error)
            return jsonify({"error": "No hay dataset disponible"}), 503

        if ficha is None:
            return jsonify({"error": "Cafetería no encontrada"}), 404

        logger.info("ficha_ok item_id=%s", item_id)

        return jsonify(ficha)

    return blueprint
