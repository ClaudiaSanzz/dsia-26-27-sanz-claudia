import pandas as pd
import pytest
from flask import Flask

from app.routers.cafes import create_cafes_blueprint
from starter.catalog_service import CatalogService, normalizar_valoracion
from starter.rutas import ruta_dataset


@pytest.fixture
def csv_pequeno(tmp_path):
    # Dataset mínimo con dos cafeterías y tres reseñas
    datos = pd.DataFrame({
        "reviewId": [1, 2, 3],
        "itemId": ["10", "10", "20"],
        "name": ["Café Azul", "Café Azul", "Brunch Rojo"],
        "city": ["Madrid", "Madrid", "Madrid"],
        "rating_cafeteria": [45, 45, 40],
        "priceInterval": ["$$", "$$", "$"],
        "categorias": ["Café", "Café", "Brunch"],
        "url_cafeteria": ["https://www.tripadvisor.com/a"] * 3,
        "rating_review": [50, 40, 30],
        "texto_review": [
            "Un café buenísimo, el personal muy amable y el sitio precioso",
            "Muy buen ambiente para trabajar con el portátil toda la tarde",
            "Corto",
        ],
    })

    ruta = tmp_path / "cafes.csv"
    datos.to_csv(ruta, index=False)

    return ruta


@pytest.fixture
def client(csv_pequeno):
    servicio = CatalogService(csv_pequeno)

    app = Flask(__name__)
    app.register_blueprint(create_cafes_blueprint(lambda: servicio))
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


def test_normalizar_valoracion():
    assert normalizar_valoracion(45) == 4.5
    assert normalizar_valoracion(3.5) == 3.5
    assert normalizar_valoracion("hola") is None
    assert normalizar_valoracion(99) is None


def test_catalogo_servicio(csv_pequeno):
    cafes = CatalogService(csv_pequeno).catalogo()

    assert [c["name"] for c in cafes] == ["Brunch Rojo", "Café Azul"]
    assert cafes[1]["n_reviews"] == 2
    assert cafes[1]["rating"] == 4.5


def test_endpoint_cafes(client):
    respuesta = client.get("/cafes")

    assert respuesta.status_code == 200
    assert respuesta.get_json()["total"] == 2


def test_endpoint_cafes_busqueda(client):
    respuesta = client.get("/cafes?q=azul")

    datos = respuesta.get_json()
    assert datos["total"] == 1
    assert datos["cafes"][0]["itemId"] == "10"


def test_endpoint_ficha(client):
    respuesta = client.get("/cafes/10")

    assert respuesta.status_code == 200

    ficha = respuesta.get_json()
    assert ficha["cafe"]["name"] == "Café Azul"
    assert ficha["stats"] == {"reviews": 2, "media": 4.5}
    assert len(ficha["reviews"]) == 2


def test_endpoint_ficha_no_existe(client):
    respuesta = client.get("/cafes/999")

    assert respuesta.status_code == 404


def test_ruta_dataset_variable(monkeypatch, csv_pequeno):
    monkeypatch.setenv("CAFES_DATA_PATH", str(csv_pequeno))

    assert ruta_dataset() == csv_pequeno


def test_ruta_dataset_comprimido(monkeypatch, tmp_path, csv_pequeno):
    # Si en data/ solo está el .gz, se usa ese
    monkeypatch.delenv("CAFES_DATA_PATH", raising=False)
    monkeypatch.chdir(tmp_path)

    (tmp_path / "data").mkdir()
    pd.read_csv(csv_pequeno).to_csv(
        tmp_path / "data" / "cafeterias_limpias.csv.gz", index=False
    )

    ruta = ruta_dataset()
    assert ruta.name == "cafeterias_limpias.csv.gz"
    assert len(pd.read_csv(ruta)) == 3
