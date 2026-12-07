"""Pruebas de los rankings de COFI."""

import json

import pytest

from flask import Flask

from starter import ranking_routes
from starter.ranking_routes import ranking_blueprint
from starter.ranking_service import load_rankings


@pytest.fixture
def datos_rankings():

    return {
        "provider": "mock",
        "generated_at": "2026-11-29T12:00:00+00:00",
        "rankings": {
            "estudiar": {
                "titulo": "Mejores para estudiar",
                "cafeterias": [
                    {
                        "position": 1,
                        "name": "Cafetería de prueba",
                        "compatibility": 90
                    }
                ]
            }
        }
    }


@pytest.fixture
def client(monkeypatch, datos_rankings):

    monkeypatch.setattr(
        ranking_routes,
        "load_rankings",
        lambda: datos_rankings
    )

    app = Flask(__name__)

    app.register_blueprint(
        ranking_blueprint
    )

    return app.test_client()


def test_load_rankings(tmp_path, datos_rankings):

    path = tmp_path / "rankings.json"

    path.write_text(
        json.dumps(datos_rankings),
        encoding="utf-8"
    )

    result = load_rankings(path)

    assert result == datos_rankings


def test_get_rankings(client):

    response = client.get("/rankings")

    assert response.status_code == 200

    assert "rankings" in response.get_json()


def test_get_category(client):

    response = client.get(
        "/rankings/estudiar"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["titulo"] == "Mejores para estudiar"


def test_invalid_category(client):

    response = client.get(
        "/rankings/no_existe"
    )

    assert response.status_code == 404


def test_missing_rankings(monkeypatch, client):

    def missing():
        raise FileNotFoundError

    monkeypatch.setattr(
        ranking_routes,
        "load_rankings",
        missing
    )

    response = client.get("/rankings")

    assert response.status_code == 503