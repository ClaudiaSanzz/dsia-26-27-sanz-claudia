"""Endpoints de los rankings de COFI."""

from flask import Blueprint, jsonify

from starter.ranking_service import load_rankings


ranking_blueprint = Blueprint(
    "rankings",
    __name__
)


@ranking_blueprint.get("/rankings")
def get_rankings():

    try:
        data = load_rankings()

    except FileNotFoundError:
        return jsonify({
            "error": "Los rankings todavía no están disponibles"
        }), 503

    return jsonify(data)


@ranking_blueprint.get("/rankings/<category>")
def get_ranking(category):

    try:
        data = load_rankings()

    except FileNotFoundError:
        return jsonify({
            "error": "Los rankings todavía no están disponibles"
        }), 503

    rankings = data["rankings"]

    if category not in rankings:
        return jsonify({
            "error": "Categoría no encontrada"
        }), 404

    return jsonify(rankings[category])