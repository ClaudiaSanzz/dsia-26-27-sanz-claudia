from starter.recommendation_service import RecommendationService


def test_rank_candidates(monkeypatch):

    monkeypatch.setenv("MODO_IA", "mock")

    service = RecommendationService()

    preferences = [
        "café de especialidad",
        "terraza"
    ]

    candidates = [
        {
            "itemId": "1",
            "name": "Cafe A",
            "similarity": 0.8
        },
        {
            "itemId": "2",
            "name": "Cafe B",
            "similarity": 0.9
        }
    ]

    evaluations = {
        "1": {
            "café de especialidad": "confirmed",
            "terraza": "confirmed"
        },
        "2": {
            "café de especialidad": "confirmed",
            "terraza": "unknown"
        }
    }

    monkeypatch.setattr(
        service.ai,
        "evaluate_candidates",
        lambda preferences, candidates: evaluations
    )

    result = service.rank_candidates(
        preferences, candidates
    )

    # La mejor cafetería debe aparecer primero
    assert result[0]["name"] == "Cafe A"

    # Comprobamos la compatibilidad
    assert result[0]["compatibility"] == 100
    assert result[1]["compatibility"] == 50

    # Comprobamos la cobertura de información
    assert result[0]["evidence_coverage"] == 100
    assert result[1]["evidence_coverage"] == 50


def test_rank_candidates_empty(monkeypatch):

    monkeypatch.setenv("MODO_IA", "mock")

    service = RecommendationService()

    assert service.rank_candidates([], []) == []