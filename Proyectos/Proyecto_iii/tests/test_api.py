import pytest

from api import CafeMatchAPI


@pytest.fixture
def client(monkeypatch):
    # Evitamos llamadas reales a NVIDIA
    monkeypatch.setenv("MODO_IA", "mock")

    api = CafeMatchAPI()
    api.app.config["TESTING"] = True

    with api.app.test_client() as client:
        yield client, api


def test_health(client):
    http, api = client

    response = http.get("/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
    assert "checks" in response.get_json()


def test_health_degraded(client, monkeypatch, tmp_path):
    http, api = client

    # Simulamos que no existen los archivos
    monkeypatch.chdir(tmp_path)

    response = http.get("/health")

    assert response.status_code == 503
    assert response.get_json()["status"] == "degraded"


def test_analyze_ok(client):
    http, api = client

    response = http.post(
        "/analyze",
        json={"text": "Me encantó el café y el ambiente"}
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["sentiment"] in ["positivo", "negativo", "neutro"]
    assert data["provider"] == "mock"
    assert data["model"] == "sklearn"
    assert "summary" in data
    assert "features" in data
    assert "request_id" in data
    assert "latency_ms" in data


def test_analyze_empty(client):
    http, api = client

    response = http.post(
        "/analyze",
        json={"text": ""}
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_analyze_missing_text(client):
    http, api = client

    response = http.post("/analyze", json={})

    assert response.status_code == 400


def test_analyze_dependency_error(client, monkeypatch):
    http, api = client

    # Simulamos una caída del servicio de IA
    def fail_analyze(text):
        raise RuntimeError("NVIDIA no disponible")

    service = api.get_service()

    monkeypatch.setattr(
        service,
        "analyze",
        fail_analyze
    )

    response = http.post(
        "/analyze",
        json={"text": "El café estaba muy bueno"}
    )

    assert response.status_code == 503

    data = response.get_json()

    assert "error" in data
    assert "request_id" in data


def test_recommend_ok(client):
    http, api = client

    # Simulamos el servicio para no cargar el dataset
    class FakeRecommendationService:
        ai = type("AI", (), {"mode": "mock"})()

        def recommend(self, mode, preferences):
            return [
                {
                    "name": "Cafetería de prueba",
                    "compatibilidad": 0.9
                }
            ]

    api.recommendation_service = FakeRecommendationService()

    response = http.post(
        "/recommend",
        json={
            "mode": "focus",
            "preferences": ["quiet", "work"]
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data["recommendations"]) == 1
    assert data["provider"] == "mock"
    assert "request_id" in data
    assert "latency_ms" in data


def test_recommend_invalid_mode(client):
    http, api = client

    response = http.post(
        "/recommend",
        json={
            "mode": "inventado",
            "preferences": ["quiet"]
        }
    )

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_recommend_missing_text(client):
    http, api = client

    response = http.post(
        "/recommend",
        json={"mode": "libre", "text": ""}
    )

    assert response.status_code == 400


def test_recommend_dependency_error(client):
    http, api = client

    # Simulamos una caída del recomendador
    class FakeRecommendationService:
        def recommend(self, mode, preferences):
            raise RuntimeError("Servicio no disponible")

    api.recommendation_service = FakeRecommendationService()

    response = http.post(
        "/recommend",
        json={
            "mode": "focus",
            "preferences": ["quiet"]
        }
    )

    assert response.status_code == 503
    assert "request_id" in response.get_json()



def test_metrics(client):
    http, api = client

    # Generamos algo de tráfico antes de pedir las métricas
    http.get("/health")
    http.post("/analyze", json={"text": ""})

    response = http.get("/metrics")

    assert response.status_code == 200

    data = response.get_json()

    assert data["ai_mode"] == "mock"
    assert data["requests"]["total_requests"] >= 2
    assert "GET /health" in data["requests"]["endpoints"]
    assert data["requests"]["status_codes"].get("400", 0) >= 1
    assert data["model"]["model_file"]["exists"] is True
    assert isinstance(data["logs"], list)


def test_metrics_recent_logs(client):
    http, api = client

    # Un texto vacío genera un warning que debe verse en los logs
    http.post("/analyze", json={"text": "   "})

    data = http.get("/metrics").get_json()

    assert any(
        "invalid_input" in log["message"]
        for log in data["logs"]
    )
