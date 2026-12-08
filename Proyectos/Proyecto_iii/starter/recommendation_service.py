
"""Servicio de recomendaciones de COFI."""

import os
import re

import pandas as pd

from starter.ia_client import AIClient
from starter.loader import CafeLoader
from starter.profiles import CafeProfiles
from starter.recommender import CafeRecommender
from starter.review_search import ReviewSearch
from starter.rutas import ruta_dataset

# Columnas del dataset que usa la API. userId, titulo_review, fecha_review
# e images no se usan en ningún sitio, así que no se cargan.
COLUMNAS_USADAS = [
    "reviewId", "itemId", "texto_review", "rating_review", "language",
    "url_review", "name", "city", "priceInterval", "url_cafeteria",
    "rating_cafeteria", "categorias",
]

# Columnas con pocos valores distintos que se repiten en cada reseña
COLUMNAS_CATEGORIA = [
    "name", "city", "priceInterval", "categorias", "url_cafeteria",
    "language",
]


class RecommendationService:

    def __init__(self):
        self.recommender = CafeRecommender()
        self.ai = AIClient(mode=os.getenv("MODO_IA", "mock"))

        self.reviews = None
        self.profiles = None
        self.search = None

    def load_data(self):
        """Carga los datos una sola vez."""

        if self.profiles is not None:
            return

        path = ruta_dataset()

        # Solo las columnas que usan los perfiles, el buscador y el
        # catálogo; las repetidas como "category" (ver README, Despliegue)
        self.reviews = CafeLoader().load_csv(
            path,
            columns=COLUMNAS_USADAS,
            category_columns=COLUMNAS_CATEGORIA,
        )
        self.profiles = CafeProfiles().create_profiles(
            self.reviews
        )

    def get_search(self):
        """Prepara el buscador de reseñas cuando se necesita."""

        self.load_data()

        if self.search is None:
            self.search = ReviewSearch(self.reviews)

        return self.search

    def recommend(self, mode, preferences, top_n=5):
        """Recomendación tradicional de Proyecto II."""

        self.load_data()

        results = self.recommender.recommend(
            self.profiles, mode, preferences, top_n
        )

        columns = [
            "itemId", "name", "valoracion_media",
            "num_resenas", "compatibilidad", "score"
        ]

        return results[columns].to_dict(orient="records")

    def recommend_from_text(self, text, top_n=5):
        """Búsqueda libre original de Proyecto II."""

        self.load_data()

        results, preferences = (
            self.recommender.recommend_from_text(
                self.profiles,
                self.get_search(),
                self.ai,
                text,
                top_n
            )
        )

        if results.empty:
            return {
                "recommendations": [],
                "preferences": preferences
            }

        columns = [
            "itemId", "name", "valoracion_media",
            "num_resenas", "final_score", "explanation"
        ]

        return {
            "recommendations": results[columns].to_dict(
                orient="records"
            ),
            "preferences": preferences
        }
    def get_candidates(self, preferences, top_n=10):
        # Ampliamos las preferencias con NVIDIA
        expanded = self.ai.expand_preferences(preferences)

        # Buscamos reseñas relacionadas con cada preferencia
        results = self.get_search().search_preferences(
            preferences,
            top_n=100,
            expanded=expanded
        )

        if results.empty:
            return []

        candidates = []

        # Agrupamos las reseñas por cafetería
        for item_id, group in results.groupby("itemId"):

            evidence = {}

            # Seleccionamos hasta 3 reseñas por preferencia
            for preference, reviews in group.groupby("preference"):

                reviews = reviews.sort_values(
                    "similarity",
                    ascending=False
                ).head(3)

                evidence[preference] = (
                    reviews["texto_review"].tolist()
                )

            candidates.append({
                "itemId": str(item_id),
                "name": str(group["name"].iloc[0]),
                "coverage": len(evidence),
                "similarity": float(
                    group.groupby("preference")["similarity"]
                    .max().mean()
                ),
                "evidence": evidence
            })

        # Ordenamos los candidatos por cobertura y similitud
        candidates.sort(
            key=lambda cafe: (
                cafe["coverage"],
                cafe["similarity"]
            ),
            reverse=True
        )

        return candidates[:top_n]

    def rank_candidates(self, preferences, candidates):
        if not preferences or not candidates:
            return []

        # NVIDIA evalúa las evidencias
        evaluations = self.ai.evaluate_candidates(
            preferences,
            candidates
        )

        weights = {
            "confirmed": 1.0,
            "partial": 0.5,
            "mixed": 0.25,
            "unknown": 0.0,
            "contradicted": 0.0
        }

        ranking = []

        for cafe in candidates:
            evaluation = evaluations[cafe["itemId"]]
            statuses = list(evaluation.values())

            # Calculamos el grado de compatibilidad
            points = sum(
                weights[status]
                for status in statuses
            )

            compatibility = (
                points / len(preferences)
            ) * 100

            # Calculamos cuánta información tenemos
            known = sum(
                status != "unknown"
                for status in statuses
            )

            evidence_coverage = (
                known / len(preferences)
            ) * 100

            result = cafe.copy()

            result["evaluation"] = evaluation
            result["compatibility"] = round(
                compatibility, 1
            )
            result["evidence_coverage"] = round(
                evidence_coverage, 1
            )

            result["confirmed"] = statuses.count(
                "confirmed"
            )
            result["contradicted"] = statuses.count(
                "contradicted"
            )

            ranking.append(result)

        # Priorizamos la compatibilidad y penalizamos
        # los incumplimientos en caso de empate
        ranking.sort(
            key=lambda cafe: (
                cafe["compatibility"],
                -cafe["contradicted"],
                cafe["confirmed"],
                cafe["similarity"]
            ),
            reverse=True
        )

        return ranking

    def recommend_intelligent(self, text, top_n=5):
        # Cargamos los datos
        self.load_data()

        # Interpretamos la petición del usuario
        preferences = self.ai.extract_preferences(text)

        if not preferences:
            return {
                "recommendations": [],
                "preferences": []
            }

        # Buscamos cafeterías candidatas
        candidates = self.get_candidates(
            preferences,
            top_n=15
        )

        # Evaluamos y ordenamos las cafeterías
        ranking = self.rank_candidates(
            preferences,
            candidates
        )

        # Preparamos los perfiles
        profiles = self.profiles.copy()
        profiles["itemId"] = profiles["itemId"].astype(str)
        profiles = profiles.set_index("itemId")

        recommendations = []

        for cafe in ranking:

            if cafe["compatibility"] == 0:
                continue

            item_id = cafe["itemId"]

            if item_id not in profiles.index:
                continue

            profile = profiles.loc[item_id]

            recommendations.append({
                "itemId": item_id,
                "name": cafe["name"],
                "valoracion_media": float(
                    profile["valoracion_media"]
                ),
                "num_resenas": int(
                    profile["num_resenas"]
                ),
                "compatibility": cafe["compatibility"],
                "compatibilidad": cafe["compatibility"] / 100,
                "score_match": cafe["compatibility"] / 100,
                "final_score": cafe["compatibility"] / 100,
                "evidence_coverage": cafe["evidence_coverage"],
                "evaluation": cafe["evaluation"],
                "explanation": self.create_explanation(
                    cafe["evaluation"]
                )
            })

        recommendations = recommendations[:top_n]

        # Generamos explicaciones naturales con NVIDIA
        try:
            texts = self.ai.generate_recommendation_texts(
                text,
                recommendations
            )

            for cafe in recommendations:
                cafe["explanation"] = texts.get(
                    cafe["itemId"],
                    cafe["explanation"]
                )

        except (RuntimeError, ValueError):
            # Si NVIDIA falla, conservamos la explicación original
            pass

        return {
            "recommendations": recommendations,
            "preferences": preferences
        }
    def create_explanation(self, evaluation):
        confirmed = []
        partial = []
        unknown = []
        contradicted = []
        mixed = []

        for preference, status in evaluation.items():

            if status == "confirmed":
                confirmed.append(preference)

            elif status == "partial":
                partial.append(preference)

            elif status == "unknown":
                unknown.append(preference)

            elif status == "contradicted":
                contradicted.append(preference)

            elif status == "mixed":
                mixed.append(preference)

        parts = []

        if confirmed:
            parts.append(
                "Las reseñas respaldan estas preferencias: "
                + ", ".join(confirmed) + "."
            )

        if partial:
            parts.append(
                "También encontramos coincidencias parciales en "
                + ", ".join(partial) + "."
            )

        if unknown:
            parts.append(
                "No tenemos información suficiente sobre "
                + ", ".join(unknown) + "."
            )

        if mixed:
            parts.append(
                "Existen opiniones contradictorias sobre "
                + ", ".join(mixed) + "."
            )

        if contradicted:
            parts.append(
                "Algunas reseñas indican que podría no cumplir: "
                + ", ".join(contradicted) + "."
            )

        return " ".join(parts)
    def recommend_match(self, mode, preferences, text, top_n=5):
        """Combina modo, búsqueda textual y presupuesto."""

        self.load_data()

        opciones = self.recommender.options

        if mode not in opciones:
            raise ValueError("Modo no válido")

        if not preferences:
            preferences = list(opciones[mode])

        if any(p not in opciones[mode] for p in preferences):
            raise ValueError("Preferencia no válida")

        # 1. Ranking por compatibilidad del modo
        ranking_modo = self.recommender.recommend(
            self.profiles,
            mode,
            preferences,
            top_n=100
        ).copy()

        # 2. Ranking por similitud con las reseñas
        ranking_texto = self.get_search().rank_cafes(
            text,
            top_n=100
        ).copy() if text.strip() else pd.DataFrame()

        # 3. Unimos candidatos de ambos rankings
        candidatos = set(ranking_modo["itemId"].astype(str))

        if not ranking_texto.empty:
            candidatos.update(
                ranking_texto["itemId"].astype(str)
            )

        if not candidatos:
            return {
                "recommendations": [],
                "preferences": preferences
            }

        perfiles = self.profiles.copy()
        perfiles["itemId"] = perfiles["itemId"].astype(str)

        cafes = perfiles[
            perfiles["itemId"].isin(candidatos)
        ].copy()

        # Puntuación por el modo seleccionado
        puntos_modo = ranking_modo.copy()
        puntos_modo["itemId"] = puntos_modo["itemId"].astype(str)

        cafes = cafes.merge(
            puntos_modo[["itemId", "compatibilidad"]],
            on="itemId",
            how="left"
        )

        cafes["compatibilidad"] = (
            cafes["compatibilidad"]
            .fillna(-1)
            .clip(-1, 1)
        )

        # Pasamos la compatibilidad al intervalo [0, 1]
        cafes["puntos_modo"] = (
            cafes["compatibilidad"] + 1
        ) / 2

        # Puntuación textual
        if not ranking_texto.empty:
            ranking_texto["itemId"] = (
                ranking_texto["itemId"].astype(str)
            )

            columnas = [
                "itemId", "score", "example_review"
            ]

            cafes = cafes.merge(
                ranking_texto[columnas].rename(
                    columns={"score": "puntos_texto"}
                ),
                on="itemId",
                how="left"
            )
        else:
            cafes["puntos_texto"] = 0.0
            cafes["example_review"] = ""

        maximo = cafes["puntos_texto"].max()

        if pd.notna(maximo) and maximo > 0:
            cafes["puntos_texto"] = (
                cafes["puntos_texto"].fillna(0) / maximo
            )
        else:
            cafes["puntos_texto"] = 0.0

        # 4. Valoración general como criterio secundario
        cafes["puntos_valoracion"] = (
            cafes["valoracion_media"]
            .fillna(0)
            .clip(0, 5) / 5
        )

        cafes["score_match"] = (
            cafes["puntos_modo"] * 0.50
            + cafes["puntos_texto"] * 0.35
            + cafes["puntos_valoracion"] * 0.15
        )

        # 5. Detectamos si el usuario busca algo económico
        busca_barato = bool(re.search(
            r"barat|econ[oó]mic|asequible|"
            r"no quiero que sea caro|no muy caro|"
            r"poco dinero|precio bajo|presupuesto",
            text.lower()
        ))

        # Recuperamos el intervalo de precios del CSV
        if "priceInterval" in self.reviews.columns:
            precios = (
                self.reviews
                .groupby("itemId")["priceInterval"]
                .first()
            )
            precios.index = precios.index.astype(str)

            cafes["precio"] = cafes["itemId"].map(precios)
        else:
            cafes["precio"] = None

        def precio_economico(valor):
            """Puntúa el precio si hay datos disponibles."""

            if pd.isna(valor):
                return 0.0

            grupos = re.findall(r"\$+", str(valor))

            if not grupos:
                return 0.0

            nivel = min(len(grupo) for grupo in grupos)

            if nivel == 1:
                return 1.0

            if nivel == 2:
                return 0.5

            return 0.0

        if busca_barato:
            cafes["puntos_precio"] = (
                cafes["precio"].apply(precio_economico)
            )

            # El presupuesto influye realmente en el orden.
            cafes["score_match"] = (
                cafes["score_match"] * 0.60
                + cafes["puntos_precio"] * 0.40
            )

        # 6. Reordenamos según las necesidades del usuario
        cafes = cafes.sort_values(
            "score_match",
            ascending=False
        ).head(top_n).copy()

        # 7. NVIDIA explica cada recomendación
        explicaciones = []

        for _, cafe in cafes.iterrows():
            reseña = cafe.get("example_review", "")

            if not isinstance(reseña, str) or not reseña.strip():
                # Recuperamos una reseña real si no apareció
                # en el ranking de similitud textual.
                disponibles = self.reviews[
                    self.reviews["itemId"].astype(str)
                    == cafe["itemId"]
                ]["texto_review"].dropna()

                reseña = (
                    str(disponibles.iloc[0])
                    if not disponibles.empty else ""
                )

            if reseña:
                explicacion = self.ai.explain_recommendation(
                    text,
                    str(cafe["name"]),
                    reseña
                )
            else:
                explicacion = (
                    "No tenemos una reseña suficiente "
                    "para justificar esta recomendación."
                )

            explicaciones.append(explicacion)

        cafes["explanation"] = explicaciones

        columnas = [
            "itemId", "name", "valoracion_media",
            "num_resenas", "compatibilidad",
            "score_match", "precio", "explanation"
        ]

        cafes = cafes[columnas].copy()

        # Evitamos NaN en la respuesta JSON
        cafes = cafes.astype(object).where(
            pd.notna(cafes), None
        )

        return {
            "recommendations": cafes.to_dict(orient="records"),
            "preferences": preferences
        }
