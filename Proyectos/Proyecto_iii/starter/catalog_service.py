"""Catálogo de cafeterías y fichas individuales.

Antes el dashboard leía el CSV directamente para pintar el catálogo y las
fichas. Lo he movido a la API para que toda la información que se ve en la
web salga del backend (y para no cargar el dataset dos veces, una en Flask
y otra en Streamlit).

Solo se leen las columnas que hacen falta, así ocupa bastante menos memoria
que cargar el CSV entero.
"""

from functools import lru_cache

import pandas as pd

from starter.rutas import ruta_dataset


COLUMNAS_CAFE = [
    "itemId",
    "name",
    "city",
    "rating_cafeteria",
    "priceInterval",
    "categorias",
    "url_cafeteria",
]

COLUMNAS_RESENA = [
    "reviewId",
    "rating_review",
    "texto_review",
    "language",
]


def normalizar_valoracion(valor):
    """Pasa valoraciones tipo 35 o 3.5 a escala 0-5 (o None)."""

    numero = pd.to_numeric(valor, errors="coerce")

    if pd.isna(numero):
        return None

    if 5 < numero <= 50:
        numero /= 10

    if not 0 <= numero <= 5:
        return None

    return round(float(numero), 2)


def _limpio(valor):
    """Convierte NaN en None para que el JSON sea válido."""

    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None

    # Tipos de numpy (int64, float64...) a tipos normales de Python
    if hasattr(valor, "item"):
        valor = valor.item()
        if isinstance(valor, float) and pd.isna(valor):
            return None

    return valor


class CatalogService:
    """Sirve el catálogo de cafeterías y la ficha de cada una."""

    def __init__(self, path=None, cargar_reviews=None):
        """
        path: CSV a leer (si no, el de ruta_dataset()).
        cargar_reviews: función que devuelve un DataFrame ya cargado. La
        API la usa para reutilizar las reseñas que ya tiene en memoria el
        recomendador, en vez de leer el CSV otra vez (importante con el
        límite de memoria de Render).
        """
        self.path = path
        self.cargar_reviews = cargar_reviews
        self.datos = None

    def cargar(self):
        if self.datos is not None:
            return self.datos

        if self.cargar_reviews is not None:
            datos = self.cargar_reviews()
            columnas = [
                c for c in COLUMNAS_CAFE + COLUMNAS_RESENA
                if c in datos.columns
            ]
            # Con Copy-on-Write (pandas 3) esto no duplica los textos en memoria
            datos = datos[columnas]
            datos["itemId"] = datos["itemId"].astype(str)
            datos["reviewId"] = datos["reviewId"].astype(str)
        else:
            datos = pd.read_csv(
                self.path or ruta_dataset(),
                usecols=lambda c: c in COLUMNAS_CAFE + COLUMNAS_RESENA,
                dtype={"itemId": str, "reviewId": str},
            )

        # Por si se usa un CSV con menos columnas (por ejemplo en tests)
        for columna in COLUMNAS_CAFE + COLUMNAS_RESENA:
            if columna not in datos.columns:
                datos[columna] = None

        self.datos = datos.dropna(subset=["itemId", "name"])
        return self.datos

    def catalogo(self, busqueda=""):
        """Lista de cafeterías únicas ordenadas por nombre."""

        datos = self.cargar()

        cafes = datos.drop_duplicates("itemId")[COLUMNAS_CAFE].copy()

        resenas = datos.groupby("itemId")["reviewId"].nunique()
        cafes["n_reviews"] = cafes["itemId"].map(resenas).fillna(0)

        if busqueda.strip():
            cafes = cafes[
                cafes["name"].str.contains(
                    busqueda.strip(), case=False, na=False, regex=False
                )
            ]

        cafes = cafes.sort_values("name")

        return [
            {
                "itemId": fila["itemId"],
                "name": fila["name"],
                "city": _limpio(fila["city"]),
                "rating": normalizar_valoracion(fila["rating_cafeteria"]),
                "rating_cafeteria": _limpio(fila["rating_cafeteria"]),
                "priceInterval": _limpio(fila["priceInterval"]),
                "categorias": _limpio(fila["categorias"]),
                "n_reviews": int(fila["n_reviews"]),
            }
            for fila in cafes.to_dict(orient="records")
        ]

    def ficha(self, item_id, max_resenas=2):
        """Datos de una cafetería, estadísticas y algunas reseñas."""

        datos = self.cargar()
        reviews = datos[datos["itemId"] == str(item_id)]

        if reviews.empty:
            return None

        cafe = reviews.iloc[0]

        valoraciones = reviews["rating_review"].apply(normalizar_valoracion)
        media = pd.to_numeric(valoraciones, errors="coerce").mean()

        # Reseñas con algo de texto y sin repetir
        resenas = reviews.dropna(subset=["texto_review"]).copy()
        resenas["texto_review"] = (
            resenas["texto_review"].astype(str).str.strip()
        )
        resenas = resenas[resenas["texto_review"].str.len() >= 40]
        resenas = resenas.drop_duplicates(subset=["texto_review"])

        # La web está en español: primero las reseñas en español
        resenas["_orden"] = (resenas["language"] != "es").astype(int)
        resenas = resenas.sort_values("_orden", kind="stable")
        resenas = resenas.head(max_resenas)

        return {
            "cafe": {
                columna: _limpio(cafe[columna]) for columna in COLUMNAS_CAFE
            },
            "stats": {
                "reviews": int(reviews["reviewId"].nunique()),
                "media": None if pd.isna(media) else round(float(media), 2),
            },
            "reviews": [
                {
                    "reviewId": _limpio(fila["reviewId"]),
                    "rating": normalizar_valoracion(fila["rating_review"]),
                    "texto": fila["texto_review"],
                }
                for fila in resenas.to_dict(orient="records")
            ],
        }


@lru_cache(maxsize=1)
def get_catalog_service():
    return CatalogService()
