"""Generación de rankings inteligentes de COFI."""

import json
from pathlib import Path
from datetime import datetime, timezone

from starter.recommendation_service import RecommendationService


CATEGORIAS = {
    "estudiar": {
        "titulo": "Mejores para estudiar",
        "icono": "📚",
        "descripcion": "Tu rincón perfecto para concentrarte.",
        "consulta": (
            "Cafeterías tranquilas para estudiar o trabajar, "
            "con mesas cómodas, wifi y enchufes."
        )
    },
    "brunch": {
        "titulo": "Los mejores brunch",
        "icono": "🥞",
        "descripcion": "Desayunos que se convierten en planes.",
        "consulta": (
            "Cafeterías con brunch de calidad, "
            "tostadas, tortitas y desayunos deliciosos."
        )
    },
    "cafe": {
        "titulo": "Café de especialidad",
        "icono": "☕",
        "descripcion": "Para quienes disfrutan de cada sorbo.",
        "consulta": (
            "Cafeterías con excelente café de especialidad, "
            "granos de calidad y buena preparación."
        )
    },
    "romanticas": {
        "titulo": "Las más románticas",
        "icono": "🌹",
        "descripcion": "Rincones especiales para compartir.",
        "consulta": (
            "Cafeterías románticas con ambiente íntimo, "
            "decoración bonita y luces cálidas."
        )
    },
    "amigos": {
        "titulo": "Planes con amigos",
        "icono": "🥂",
        "descripcion": "Conversaciones que duran horas.",
        "consulta": (
            "Cafeterías cómodas para quedar con amigos, "
            "con ambiente agradable y espacio para grupos."
        )
    },
    "reposteria": {
        "titulo": "Tartas y repostería",
        "icono": "🍰",
        "descripcion": "Los pequeños caprichos más dulces.",
        "consulta": (
            "Cafeterías con tartas caseras, "
            "repostería artesanal y postres deliciosos."
        )
    },
    "matcha": {
        "titulo": "El mejor matcha",
        "icono": "🍵",
        "descripcion": "Un pequeño momento de calma.",
        "consulta": (
            "Cafeterías con matcha de calidad "
            "y deliciosas bebidas de matcha."
        )
    },
    "originales": {
        "titulo": "Las más originales",
        "icono": "✨",
        "descripcion": "Cafeterías que parecen de otro mundo.",
        "consulta": (
            "Cafeterías originales, temáticas, "
            "con decoración singular y experiencias diferentes."
        )
    },
    "economicas": {
        "titulo": "Calidad-precio",
        "icono": "🤎",
        "descripcion": "Disfrutar no tiene por qué ser caro.",
        "consulta": (
            "Cafeterías económicas con buena relación "
            "calidad-precio, buena comida y buen café."
        )
    },
    "escondidas": {
        "titulo": "Joyas escondidas",
        "icono": "🗝️",
        "descripcion": "Secretos de Madrid por descubrir.",
        "consulta": (
            "Cafeterías poco conocidas, escondidas, "
            "acogedoras y con encanto especial."
        )
    }
}


RANKINGS_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "rankings.json"
)


class RankingService:

    def __init__(self):
        self.recommender = RecommendationService()

    def generate_ranking(self, category, top_n=10):
        """Genera una clasificación mediante IA."""

        if category not in CATEGORIAS:
            raise ValueError("Categoría no válida")

        info = CATEGORIAS[category]

        result = self.recommender.recommend_intelligent(
            info["consulta"],
            top_n=top_n
        )

        cafes = result["recommendations"]

        # Asignamos una posición a cada cafetería
        for position, cafe in enumerate(cafes, start=1):
            cafe["position"] = position

        return {
            "id": category,
            "titulo": info["titulo"],
            "icono": info["icono"],
            "descripcion": info["descripcion"],
            "preferences": result["preferences"],
            "cafeterias": cafes
        }

    def generate_all(self, top_n=10):
        """Genera todas las categorías."""

        rankings = {}

        for category, info in CATEGORIAS.items():

            print(
                f"Generando: {info['titulo']}...",
                flush=True
            )

            rankings[category] = self.generate_ranking(
                category,
                top_n
            )

            total = len(rankings[category]["cafeterias"])

            print(
                f"OK: {total} cafeterías encontradas",
                flush=True
            )

        return {
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "provider": self.recommender.ai.mode,
            "rankings": rankings
        }

    def save_rankings(self, data, path=RANKINGS_PATH):
        """Guarda los resultados en JSON."""

        path = Path(path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with path.open("w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4,
                allow_nan=False
            )

        print(f"Rankings guardados en {path}")


def load_rankings(path=RANKINGS_PATH):
    """Carga rankings sin ejecutar el modelo ni NVIDIA."""

    with Path(path).open("r", encoding="utf-8") as file:
        return json.load(file)