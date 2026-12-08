import pandas as pd

from starter.review_search import ReviewSearch


def test_search_returns_results():
    # Comprobamos que encuentra reseñas relacionadas
    reviews = pd.DataFrame({
        "reviewId": [1, 2, 3],
        "itemId": [10, 20, 30],
        "name": ["Cafe A", "Cafe B", "Cafe C"],
        "texto_review": [
            "Sitio tranquilo para estudiar con el ordenador",
            "Buen brunch y deliciosas tartas",
            "Cafetería con mucho ruido"
        ]
    })

    search = ReviewSearch(reviews)
    results = search.search("tranquilo para estudiar", top_n=2)

    assert len(results) == 2
    assert results.iloc[0]["name"] == "Cafe A"


def test_no_duplicate_cafes():
    # Comprobamos que no se repiten cafeterías
    reviews = pd.DataFrame({
        "reviewId": [1, 2, 3],
        "itemId": [10, 10, 20],
        "name": ["Cafe A", "Cafe A", "Cafe B"],
        "texto_review": [
            "Sitio tranquilo para estudiar",
            "Perfecto para estudiar con ordenador",
            "Buen café y tartas"
        ]
    })

    search = ReviewSearch(reviews)
    results = search.search_cafes("estudiar", top_n=3)

    assert results["itemId"].is_unique


def test_ranking_order(monkeypatch):
    # Creamos dos cafeterías con cinco reseñas cada una
    reviews = pd.DataFrame({
        "reviewId": list(range(1, 11)),
        "itemId": [10] * 5 + [20] * 5,
        "name": ["Cafe A"] * 5 + ["Cafe B"] * 5,
        "texto_review": [
            "Tranquilo para estudiar",
            "Buen sitio para estudiar",
            "Ideal para estudiar",
            "Perfecto para estudiar",
            "Ambiente tranquilo para estudiar",
            "Comida deliciosa",
            "Tartas muy buenas",
            "Café excelente",
            "Buenos desayunos",
            "Servicio amable"
        ],
        "url_review": [f"https://example.com/review/{i}" for i in range(1, 11)]
    })

    # Simulamos el modelo de sentimientos
    class FakePredictor:
        def predict_reviews(self, data):
            data = data.copy()
            data["sentimiento_predicho"] = "positivo"
            return data

    monkeypatch.setattr(
        "starter.review_search.SentimentPredictor",
        FakePredictor
    )

    search = ReviewSearch(reviews)
    results = search.rank_cafes("estudiar", top_n=2)

    assert not results.empty
    assert results.iloc[0]["name"] == "Cafe A"
    assert results["score"].is_monotonic_decreasing


def test_search_without_matches():
    # Comprobamos una búsqueda sin coincidencias
    reviews = pd.DataFrame({
        "reviewId": [1, 2],
        "itemId": [10, 20],
        "name": ["Cafe A", "Cafe B"],
        "texto_review": [
            "Café y tartas",
            "Desayuno delicioso"
        ]
    })

    search = ReviewSearch(reviews)
    results = search.search("astronautas", top_n=5)

    assert (results["similarity"] == 0).all()


def test_rank_without_matches():
    # No debe recomendar cafeterías sin coincidencias
    reviews = pd.DataFrame({
        "reviewId": list(range(1, 6)),
        "itemId": [10] * 5,
        "name": ["Cafe A"] * 5,
        "texto_review": ["Café y tartas"] * 5
    })

    search = ReviewSearch(reviews)
    results = search.rank_cafes("astronautas")

    assert results.empty


def test_rank_excludes_negative_reviews(monkeypatch):
    # Comprobamos que se descartan opiniones negativas
    reviews = pd.DataFrame({
        "reviewId": list(range(1, 11)),
        "itemId": [10] * 5 + [20] * 5,
        "name": ["Cafe A"] * 5 + ["Cafe B"] * 5,
        "texto_review": (
            ["Sitio tranquilo para estudiar"] * 5
            + ["Buen sitio para estudiar"] * 5
        ),
        "url_review": [
        f"https://example.com/review/{i}"
        for i in range(1, 11)
        ]
    })

    class FakePredictor:
        def predict_reviews(self, data):
            data = data.copy()
            data["sentimiento_predicho"] = data["itemId"].map({
                10: "negativo",
                20: "positivo"
            })
            return data

    monkeypatch.setattr(
        "starter.review_search.SentimentPredictor",
        FakePredictor
    )

    search = ReviewSearch(reviews)
    results = search.rank_cafes("estudiar")

    assert len(results) == 1
    assert results.iloc[0]["name"] == "Cafe B"

def test_search_preferences_expanded():
    reviews = pd.DataFrame({
        "reviewId": [1, 2, 3],
        "itemId": [10, 20, 30],
        "name": ["Cafe A", "Cafe B", "Cafe C"],
        "texto_review": [
            "Buen matcha",
            "Excellent matcha",
            "Tartas deliciosas"
        ]
    })

    search = ReviewSearch(reviews)

    results = search.search_preferences(
        ["matcha"],
        expanded={
            "matcha": ["matcha", "matcha latte"]
        }
    )

    assert set(results["reviewId"]) == {1, 2}
    assert results["reviewId"].is_unique
    assert (results["preference"] == "matcha").all()


def test_search_preferences_without_matches():
    reviews = pd.DataFrame({
        "reviewId": [1],
        "itemId": [10],
        "name": ["Cafe A"],
        "texto_review": ["Buen café y tartas"]
    })

    search = ReviewSearch(reviews)

    results = search.search_preferences(["astronautas"])

    assert results.empty

def test_search_igual_que_ordenar_todo():
    # El buscador con índices de numpy debe dar lo mismo que calcular
    # cosine_similarity y ordenar todas las reseñas (como antes)
    import numpy as np
    from sklearn.metrics.pairwise import cosine_similarity

    reviews = pd.DataFrame({
        "reviewId": list(range(1, 9)),
        "itemId": [10, 10, 20, 20, 30, 30, 40, 40],
        "name": ["A", "A", "B", "B", "C", "C", "D", "D"],
        "texto_review": [
            "Sitio tranquilo para estudiar",
            "Muy tranquilo, buen wifi para estudiar",
            "Brunch con amigos",
            "Buen brunch y tartas",
            "Matcha de especialidad",
            "Café de especialidad",
            "Terraza muy agradable",
            "Mucho ruido",
        ],
    })

    search = ReviewSearch(reviews)
    query = "tranquilo para estudiar con wifi"

    esperado = cosine_similarity(
        search.vectorizer.transform([query]), search.vectors
    ).ravel()
    assert np.allclose(search.similarities(query), esperado)

    results = search.search(query, top_n=3)
    orden = np.argsort(-esperado, kind="stable")[:3]
    assert list(results["reviewId"]) == list(reviews["reviewId"].iloc[orden])
    assert results["similarity"].is_monotonic_decreasing


def test_rank_predice_solo_candidatas(monkeypatch):
    # El modelo de sentimiento solo debe recibir las mejores candidatas
    reviews = pd.DataFrame({
        "reviewId": list(range(1, 21)),
        "itemId": [10] * 10 + [20] * 10,
        "name": ["Cafe A"] * 10 + ["Cafe B"] * 10,
        "texto_review": ["Ideal para estudiar"] * 10
        + ["Bueno para estudiar a veces"] * 10,
        "url_review": [f"https://example.com/review/{i}" for i in range(20)],
    })
    tamanos = []

    class FakePredictor:
        def predict_reviews(self, data):
            tamanos.append(len(data))
            data = data.copy()
            data["sentimiento_predicho"] = "positivo"
            return data

    monkeypatch.setattr(
        "starter.review_search.SentimentPredictor", FakePredictor
    )
    monkeypatch.setattr("starter.review_search.CANDIDATOS_SENTIMIENTO", 4)

    search = ReviewSearch(reviews)
    results = search.rank_cafes("estudiar")

    assert tamanos == [4]
    assert not results.empty
    assert results["total_reviews"].tolist() == [10] * len(results)
