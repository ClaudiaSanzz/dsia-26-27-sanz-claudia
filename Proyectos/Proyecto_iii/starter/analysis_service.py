import os

from starter.ia_client import AIClient
from starter.predict import SentimentPredictor


class AnalysisService:

    def __init__(self):
        # Reutilizamos las clases del Proyecto II
        self.predictor = SentimentPredictor()
        self.ai = AIClient(mode=os.getenv("MODO_IA", "mock"))

    def analyze(self, text):
        # Predicción del sentimiento con sklearn
        sentiment = self.predictor.predict(text)

        # Análisis de características con IA
        features = self.ai.analyze_review(text)

        return {
            "summary": f"Sentimiento de la reseña: {sentiment}",
            "sentiment": str(sentiment),
            "features": features,
            "provider": self.ai.mode,
            "model": "sklearn"
        }

