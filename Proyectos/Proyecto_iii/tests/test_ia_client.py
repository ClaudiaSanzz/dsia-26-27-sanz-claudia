import pytest

from starter.ia_client import AIClient


def test_mock_preferences():
    ai = AIClient("mock")

    result = ai.interpret_preferences(
        "Quiero estudiar en un sitio tranquilo con wifi"
    )

    assert result["quiet"] is True
    assert result["work"] is True
    assert result["wifi"] is True
    assert result["matcha"] is False
    assert result["brunch"] is False


def test_invalid_mode():
    with pytest.raises(ValueError):
        AIClient("incorrecto")


def test_real_preferences(monkeypatch):
    # Simulamos la respuesta de NVIDIA
    expected = {
        "quiet": True,
        "work": True,
        "wifi": False,
        "matcha": True,
        "brunch": False
    }

    ai = AIClient("mock")
    ai.mode = "real"

    monkeypatch.setattr(ai, "ask_nvidia", lambda prompt: expected)

    result = ai.interpret_preferences(
        "Quiero trabajar en un sitio tranquilo con matcha"
    )

    assert result == expected


def test_invalid_nvidia_response(monkeypatch):
    # Simulamos una respuesta con un valor incorrecto
    ai = AIClient("mock")
    ai.mode = "real"

    monkeypatch.setattr(
        ai,
        "ask_nvidia",
        lambda prompt: {"quiet": "sí"}
    )

    with pytest.raises(ValueError):
        ai.interpret_preferences("Quiero una cafetería tranquila")


def test_nvidia_json_invalido():
    from unittest.mock import MagicMock
    import pytest

    from starter.ia_client import AIClient

    ai = AIClient(mode="mock")
    ai.client = MagicMock()
    ai.client.chat.completions.create.return_value.choices[0].message.content = "Esto no es JSON"

    with pytest.raises(ValueError, match="JSON no válido"):
        ai.ask_nvidia("Analiza esta reseña")


def test_nvidia_error_conexion():
    from unittest.mock import MagicMock
    import pytest

    from starter.ia_client import AIClient

    ai = AIClient(mode="mock")
    ai.client = MagicMock()
    ai.client.chat.completions.create.side_effect = ConnectionError("Sin conexión")

    with pytest.raises(RuntimeError, match="Error al conectar con NVIDIA"):
        ai.ask_nvidia("Analiza esta reseña")

def test_extract_preferences_real(monkeypatch):
    ai = AIClient("mock")
    ai.mode = "real"

    expected = [
        "ambiente tranquilo",
        "enchufes",
        "buen matcha"
    ]

    # Simulamos la respuesta de NVIDIA
    monkeypatch.setattr(
        ai,
        "ask_nvidia",
        lambda prompt: {"preferences": expected}
    )

    result = ai.extract_preferences(
        "Busco un sitio tranquilo con enchufes y matcha"
    )

    assert result == expected


def test_extract_preferences_mock():
    ai = AIClient("mock")

    result = ai.extract_preferences("Quiero buen café")

    assert result == ["Quiero buen café"]


def test_extract_preferences_empty():
    ai = AIClient("mock")

    assert ai.extract_preferences("") == []


def test_extract_preferences_invalid_response(monkeypatch):
    ai = AIClient("mock")
    ai.mode = "real"

    monkeypatch.setattr(
        ai,
        "ask_nvidia",
        lambda prompt: {"preferences": "matcha"}
    )

    with pytest.raises(ValueError):
        ai.extract_preferences("Quiero matcha")

def test_expand_preferences_real(monkeypatch):
    ai = AIClient("mock")
    ai.mode = "real"

    monkeypatch.setattr(
        ai,
        "ask_nvidia",
        lambda prompt: {
            "enchufes": ["power outlets", "sockets"]
        }
    )

    result = ai.expand_preferences(["enchufes"])

    assert result == {
        "enchufes": ["enchufes", "power outlets", "sockets"]
    }


def test_expand_preferences_mock():
    ai = AIClient("mock")

    result = ai.expand_preferences(["matcha"])

    assert result == {"matcha": ["matcha"]}

def test_evaluate_candidates_real(monkeypatch):
    ai = AIClient("mock")
    ai.mode = "real"

    preferences = ["café de especialidad", "terraza"]

    candidates = [{
        "itemId": "1",
        "name": "Cafe A",
        "evidence": {
            "café de especialidad": [
                "Excelente specialty coffee"
            ]
        }
    }]

    monkeypatch.setattr(
        ai,
        "ask_nvidia",
        lambda prompt: {
            "1": {
                "café de especialidad": "confirmed",
                "terraza": "confirmed"
            }
        }
    )

    result = ai.evaluate_candidates(
        preferences, candidates
    )

    assert result["1"]["café de especialidad"] == "confirmed"
    assert result["1"]["terraza"] == "unknown"


def test_evaluate_candidates_mock():
    ai = AIClient("mock")

    candidates = [{
        "itemId": "1",
        "name": "Cafe A",
        "evidence": {}
    }]

    result = ai.evaluate_candidates(
        ["terraza"], candidates
    )

    assert result == {
        "1": {"terraza": "unknown"}
    }


def test_evaluate_candidates_empty():
    ai = AIClient("mock")

    assert ai.evaluate_candidates([], []) == {}



def test_mock_analisis_palabras_clave():
    # El mock detecta características y su polaridad por palabras clave
    ai = AIClient("mock")

    result = ai.analyze_review(
        "El café estaba buenísimo y el personal muy amable, "
        "aunque había mucho ruido."
    )

    assert result["bebidas"] == "positivo"
    assert result["atencion"] == "positivo"
    assert result["ruido"] == "negativo"
    assert result["precio"] == "no_mencionado"


def test_mock_analisis_negacion():
    # "no estaba bueno" tiene que salir negativo
    ai = AIClient("mock")

    result = ai.analyze_review("El café no estaba bueno")

    assert result["bebidas"] == "negativo"
