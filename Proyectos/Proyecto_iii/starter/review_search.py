import joblib
import numpy as np
import pandas as pd

from starter.predict import SentimentPredictor

# Cuántas reseñas (las más parecidas a la búsqueda) pasan por el modelo de
# sentimiento en rank_cafes. Antes se predecían todas las que tenían
# similitud > 0 (decenas de miles) y eso disparaba la memoria en Render.
CANDIDATOS_SENTIMIENTO = 3000


class ReviewSearch:

    def __init__(self, reviews):
        # Con Copy-on-Write (pandas 3) no hace falta copiar el DataFrame:
        # si alguien lo modifica fuera, aquí no cambia
        self.reviews = reviews
        self.vectorizer = joblib.load("models/vectorizer.joblib")

        # Convertimos las reseñas en vectores
        texts = self.reviews["texto_review"].fillna("")
        self.vectors = self.vectorizer.transform(texts)

        # Reseñas totales por cafetería (no cambia entre búsquedas)
        self.total_reviews = self.reviews.groupby("itemId").size()

    def similarities(self, query):
        """Similitud del coseno de la búsqueda con cada reseña (array numpy).

        El TF-IDF ya sale normalizado (norma L2), así que el coseno es el
        producto escalar. cosine_similarity volvía a normalizar y copiaba
        la matriz entera de reseñas en cada búsqueda.
        """
        query_vector = self.vectorizer.transform([query])
        producto = self.vectors @ query_vector.T
        similarities = producto.toarray().ravel()

        # Liberamos las matrices temporales
        del query_vector, producto

        return similarities

    def top_indices(self, similarities, top_n, only_matches=False):
        """Posiciones de las top_n reseñas más parecidas, de mayor a menor.

        Trabaja solo con arrays de numpy; no toca el DataFrame. En caso de
        empate manda la posición en el CSV, para que el orden sea estable.
        """
        if only_matches:
            indices = np.flatnonzero(similarities > 0)
        else:
            indices = np.arange(len(similarities))

        if top_n < len(indices):
            # argpartition separa las top_n sin ordenar todo el array
            mejores = np.argpartition(-similarities[indices], top_n - 1)
            indices = indices[mejores[:top_n]]

        orden = np.lexsort((indices, -similarities[indices]))
        return indices[orden]

    def candidates(self, indices, similarities):
        """DataFrame solo con las reseñas candidatas y su similitud."""

        results = self.reviews.iloc[indices].copy()
        results["similarity"] = similarities[indices]

        return results

    def search(self, query, top_n=10):
        # Similitud con todas las reseñas (solo un array de números)
        similarities = self.similarities(query)

        # Nos quedamos con las mejores sin copiar todas las reseñas
        indices = self.top_indices(similarities, top_n)

        return self.candidates(indices, similarities)

    def search_cafes(self, query, top_n=10):
        # Buscamos reseñas relacionadas
        results = self.search(query, top_n=100)

        # Conservamos una reseña por cafetería
        results = results.drop_duplicates(subset=["itemId"])

        return results.head(top_n)

    def search_positive_cafes(self, query, top_n=10):
        # Buscamos reseñas relacionadas
        results = self.search(query, top_n=200)

        # Comprobamos si hay coincidencias
        results = results[results["similarity"] > 0]

        if results.empty:
            return results

        # Predecimos el sentimiento
        predictor = SentimentPredictor()
        results = predictor.predict_reviews(results)

        # Conservamos las reseñas positivas
        results = results[
            results["sentimiento_predicho"] == "positivo"
        ]

        # Una reseña por cafetería
        results = results.drop_duplicates(subset=["itemId"])

        return results.head(top_n)

    def rank_cafes(self, query, top_n=10):
        # Similitud con todas las reseñas
        similarities = self.similarities(query)

        # Candidatas: las más parecidas con similitud > 0
        indices = self.top_indices(
            similarities, CANDIDATOS_SENTIMIENTO, only_matches=True
        )

        # Evitamos predecir con un DataFrame vacío
        if len(indices) == 0:
            return pd.DataFrame()

        results = self.candidates(indices, similarities)
        del similarities, indices

        # Predecimos el sentimiento solo de las candidatas
        predictor = SentimentPredictor()
        results = predictor.predict_reviews(results)

        # Conservamos las reseñas positivas
        results = results[
            results["sentimiento_predicho"] == "positivo"
        ].copy()

        if results.empty:
            return pd.DataFrame()

        # Contamos las reseñas totales por cafetería
        total_reviews = self.total_reviews

        # Seleccionamos las 3 mejores reseñas de cada cafetería
        results = results.sort_values(
            "similarity", ascending=False, kind="stable"
        )
        results = results.groupby("itemId").head(3)

        # Agrupamos por cafetería
        ranking = results.groupby("itemId").agg(
            name=("name", "first"),
            relevant_reviews=("reviewId", "count"),
            average_similarity=("similarity", "mean"),
            best_similarity=("similarity", "max"),
            example_review=("texto_review", "first"),
            example_review_id=("reviewId", "first"),
            example_review_url=("url_review", "first")
        ).reset_index()

        # Añadimos las reseñas totales
        ranking["total_reviews"] = ranking["itemId"].map(
            total_reviews
        )

        # Exigimos un mínimo de 5 reseñas totales
        ranking = ranking[
            ranking["total_reviews"] >= 5
        ].copy()

        if ranking.empty:
            return ranking

        # Suavizamos la puntuación cuando hay pocas evidencias
        global_mean = results["similarity"].mean()
        k = 3

        ranking["score"] = (
            ranking["relevant_reviews"] * ranking["average_similarity"]
            + k * global_mean
        ) / (ranking["relevant_reviews"] + k)

        # Ordenamos las cafeterías
        ranking = ranking.sort_values(
            "score", ascending=False
        )

        return ranking.head(top_n)

    def search_preferences(
        self, preferences, top_n=100, expanded=None
    ):
        all_results = []

        for preference in preferences:

            # Obtenemos los términos generados por NVIDIA
            terms = (
                expanded.get(preference, [preference])
                if expanded else [preference]
            )

            preference_results = []

            # Buscamos reseñas para cada término
            for term in terms:
                results = self.search(
                    term,
                    top_n=top_n
                ).copy()

                results = results[
                    results["similarity"] > 0
                ]

                preference_results.append(results)

            if not preference_results:
                continue

            # Unimos los resultados de cada preferencia
            results = pd.concat(
                preference_results,
                ignore_index=True
            )

            # Ordenamos por similitud
            results = results.sort_values(
                "similarity",
                ascending=False
            )

            # Eliminamos reseñas repetidas
            results = results.drop_duplicates(
                subset=["reviewId"]
            )

            results = results.head(top_n).copy()
            results["preference"] = preference

            all_results.append(results)

        if not all_results:
            return pd.DataFrame()

        return pd.concat(
            all_results,
            ignore_index=True
        )