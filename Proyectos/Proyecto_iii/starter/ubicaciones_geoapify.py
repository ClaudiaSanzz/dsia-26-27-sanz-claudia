"""Completa las ubicaciones de COFI utilizando Geoapify."""

import os
import unicodedata
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv
from starter.rutas import ruta_dataset


RAIZ = Path(__file__).resolve().parents[1]

# Primero el .env del proyecto y, si no, el de la raíz del repositorio
load_dotenv(RAIZ / ".env")
load_dotenv(RAIZ.parent / ".env")

DATOS = RAIZ / "data"

COLUMNAS = [
    "itemId", "name", "direccion", "barrio",
    "distrito", "lat", "lon", "estado", "fuente"
]


def normalizar(texto):
    """Normaliza nombres para compararlos."""

    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(
        letra for letra in texto
        if not unicodedata.combining(letra)
    )
    return " ".join(texto.lower().split())


def cargar_cafeterias():
    """Carga las cafeterías únicas del dataset."""

    ruta = ruta_dataset(usar_variable=False)

    df = pd.read_csv(
        ruta,
        usecols=["itemId", "name"],
        dtype={"itemId": str}
    )

    return df.drop_duplicates("itemId")


def cargar_ubicaciones():
    """Recupera las ubicaciones que ya tenemos."""

    ruta = DATOS / "cafeterias_ubicaciones.csv"

    if ruta.exists():
        df = pd.read_csv(ruta, dtype={"itemId": str})
    else:
        df = pd.DataFrame(columns=COLUMNAS)

    for columna in COLUMNAS:
        if columna not in df.columns:
            df[columna] = ""

    return df[COLUMNAS].fillna("")


def buscar_ubicacion(nombre, api_key):
    """Busca el establecimiento en Madrid."""

    respuesta = requests.get(
        "https://api.geoapify.com/v1/geocode/search",
        params={
            "text": f"{nombre}, Madrid, España",
            "filter": "countrycode:es",
            "bias": "proximity:-3.7038,40.4168",
            "format": "json",
            "limit": 5,
            "lang": "es",
            "apiKey": api_key
        },
        timeout=20
    )

    respuesta.raise_for_status()
    return respuesta.json().get("results", [])


def crear_fila(item_id, nombre, resultados):
    """Guarda únicamente coincidencias que parecen válidas."""

    fila = dict.fromkeys(COLUMNAS, "")

    fila["itemId"] = str(item_id)
    fila["name"] = nombre
    fila["estado"] = "no_encontrado"
    fila["fuente"] = "Geoapify"

    for lugar in resultados:
        nombre_encontrado = lugar.get("name", "")
        ciudad = lugar.get("city", "")

        # No aceptamos automáticamente otros negocios
        # o establecimientos fuera de Madrid.
        if normalizar(nombre_encontrado) != normalizar(nombre):
            continue

        if normalizar(ciudad) != "madrid":
            continue

        calle = lugar.get("street", "")
        numero = lugar.get("housenumber", "")

        if not calle:
            continue

        fila["direccion"] = (
            f"{calle}, {numero}".strip(", ")
        )

        fila["barrio"] = (
            lugar.get("neighbourhood")
            or lugar.get("suburb")
            or ""
        )

        fila["distrito"] = (
            lugar.get("district")
            or ""
        )

        fila["lat"] = lugar.get("lat", "")
        fila["lon"] = lugar.get("lon", "")

        # La coincidencia necesita revisión humana.
        fila["estado"] = "revisar"
        break

    return fila


def guardar(ubicaciones):
    """Guarda el CSV de manera segura."""

    ruta = DATOS / "cafeterias_ubicaciones.csv"
    temporal = DATOS / "cafeterias_ubicaciones.tmp"

    ubicaciones.to_csv(temporal, index=False)
    temporal.replace(ruta)


def main():
    """Busca las ubicaciones pendientes."""

    api_key = os.getenv("GEOAPIFY_API_KEY")

    if not api_key:
        print("Falta configurar GEOAPIFY_API_KEY.")
        return

    cafeterias = cargar_cafeterias()
    ubicaciones = cargar_ubicaciones()

    # Conservamos las direcciones existentes.
    encontradas = set(
        ubicaciones.loc[
            ubicaciones["estado"].isin(["revisar", "verificado"]),
            "itemId"
        ]
    )

    pendientes = cafeterias[
        ~cafeterias["itemId"].isin(encontradas)
    ]

    # Primer lote: 20 cafeterías.
    pendientes = pendientes.head(20)

    print(f"Cafeterías a consultar: {len(pendientes)}")

    for indice, (_, cafe) in enumerate(pendientes.iterrows(), 1):
        item_id = cafe["itemId"]
        nombre = cafe["name"]

        try:
            resultados = buscar_ubicacion(nombre, api_key)
        except requests.RequestException as error:
            print(f"Error consultando {nombre}: {error}")
            print("Detenemos el lote. Se conserva lo guardado.")
            break

        fila = crear_fila(item_id, nombre, resultados)

        # Sustituimos el registro anterior del mismo itemId.
        ubicaciones = ubicaciones[
            ubicaciones["itemId"] != item_id
        ]

        ubicaciones = pd.concat(
            [ubicaciones, pd.DataFrame([fila])],
            ignore_index=True
        )

        guardar(ubicaciones)

        print(
            f"[{indice}/{len(pendientes)}] "
            f"{nombre}: {fila['estado']}"
        )

    print("\nCSV actualizado correctamente.")


if __name__ == "__main__":
    main()
