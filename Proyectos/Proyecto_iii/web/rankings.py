
"""Página de rankings inteligentes de COFI."""

import os
from html import escape

import requests
import streamlit as st


API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")



CSS = """
<style>

/* Contenedor general y márgenes laterales */

.st-key-cofi_rankings {
    max-width: 1200px;
    width: 90%;
    margin: 30px auto 60px auto !important;
    padding: 0 15px;
    box-sizing: border-box;
}

/* Cabecera */

.cofi-ranking-header {
    background: linear-gradient(
        135deg, #F2E3D2, #FBF5EC
    );
    border: 1px solid #DCC3AA;
    border-radius: 24px;
    padding: 38px 30px;
    margin-bottom: 15px;
    text-align: center;
}

.cofi-ranking-header span {
    color: #914811;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 3px;
}

.cofi-ranking-header h1 {
    font-family: Georgia, serif;
    color: #593D2C;
    font-size: clamp(30px, 4vw, 44px);
    margin: 12px 0;
    font-weight: 400;
}

.cofi-ranking-header p {
    color: #866B57;
    font-size: 16px;
    max-width: 650px;
    margin: auto;
    line-height: 1.7;
}

/* Títulos de las secciones */

.cofi-ranking-section {
    text-align: center;
    margin: 15px 0 12px;
}

.cofi-ranking-section h2 {
    color: #593D2C;
    font-family: Georgia, serif;
    font-weight: 400;
    font-size: 28px;
    margin: 0 0 10px;
}

.cofi-ranking-section p {
    color: #866B57;
    font-size: 14px;
    margin: 0 0 8px;
}

/* Botones de categorías */

.st-key-cofi_rankings div[data-testid="stButton"] button {
    background-color: #FCF8F1;
    color: #694B36;
    border: 1px solid #DCC3AA;
    border-radius: 15px;
    min-height: 65px;
    padding: 12px 8px;
    font-size: 14px;
    font-weight: 500;
    transition: all 0.25s ease;
}

.st-key-cofi_rankings div[data-testid="stButton"] button:hover {
    background-color: #F0DDCA;
    border-color: #B3825B;
    color: #593D2C;
    transform: translateY(-2px);
}

.st-key-cofi_rankings div[data-testid="stButton"]
button[kind="primary"] {
    background-color: #914811;
    color: #FFFFFF;
    border-color: #914811;
}

/* Tarjetas del podio */

.cofi-podium-card {
    background: #FCF8F1;
    border: 1px solid #DCC3AA;
    border-radius: 22px;
    padding: 24px 12px;
    min-height: 245px;
    text-align: center;
    margin-top: 25px;
    box-sizing: border-box;
    box-shadow: 0 4px 15px rgba(89,61,44,0.06);
}

.cofi-podium-winner {
    background: linear-gradient(
        135deg, #EBD5BC, #F8EBDD
    );
    border: 2px solid #B88B64;
    margin-top: 0;
    min-height: 270px;
}

.cofi-podium-medal {
    font-size: 42px;
    margin-bottom: 10px;
}

.cofi-podium-name {
    font-family: Georgia, serif;
    color: #593D2C;
    font-size: 21px;
    font-weight: 600;
    margin: 12px 0;
    overflow-wrap: anywhere;
}

.cofi-podium-score {
    color: #914811;
    font-size: 32px;
    font-weight: 700;
}

.cofi-podium-details {
    color: #866B57;
    font-size: 13px;
    margin-top: 12px;
}

/* Tarjetas de clasificación */

.cofi-ranking-card {
    background: #FCF8F1;
    border: 1px solid #DCC3AA;
    border-radius: 20px;
    padding: 24px;
    margin: 10px 0;
    box-shadow: 0 4px 12px rgba(89,61,44,0.04);
    transition: transform 0.2s ease;
}

.cofi-ranking-card:hover {
    transform: translateY(-2px);
}

.cofi-ranking-top {
    display: flex;
    align-items: center;
    gap: 20px;
}

.cofi-ranking-position {
    color: #B88B64;
    font-family: Georgia, serif;
    font-size: 36px;
    font-weight: 600;
    min-width: 48px;
}

.cofi-ranking-name {
    color: #593D2C;
    font-family: Georgia, serif;
    font-size: 24px;
    font-weight: 600;
}

.cofi-ranking-details {
    color: #866B57;
    font-size: 13px;
    margin-top: 5px;
}

.cofi-ranking-info {
    flex: 1;
    min-width: 0;
    overflow-wrap: anywhere;
}

/* Puntuación de afinidad */

.cofi-ranking-score {
    color: #914811;
    background: #F0DDCA;
    border: 1px solid #DCC3AA;
    border-radius: 14px;
    padding: 10px 16px;
    font-weight: 700;
    font-size: 22px;
    text-align: center;
}

.cofi-ranking-score small {
    display: block;
    font-size: 10px;
    font-weight: 400;
}

.cofi-ranking-bar {
    background: #EBDDD0;
    border-radius: 10px;
    height: 7px;
    overflow: hidden;
    margin: 18px 0;
}

.cofi-ranking-bar-fill {
    background: linear-gradient(
        90deg, #C79B75, #914811
    );
    height: 100%;
    border-radius: 10px;
}

/* Explicaciones de la IA */

.cofi-ranking-explanation {
    background: #F4E9DC;
    border-radius: 12px;
    border-left: 3px solid #B3825B;
    padding: 14px 18px;
    color: #795E49;
    font-size: 14px;
    line-height: 1.8;
}

.cofi-ranking-explanation strong {
    color: #914811;
}

/* Información final */

.cofi-ranking-footer {
    background: #EEDDCB;
    border: 1px solid #DCC3AA;
    color: #795E49;
    border-radius: 16px;
    padding: 22px;
    margin-top: 25px;
    text-align: center;
    font-size: 13px;
    line-height: 1.8;
}

/* Adaptación a móviles */

@media (max-width: 600px) {

    .st-key-cofi_rankings {
        width: 96%;
        padding: 0 5px;
        margin: 15px auto !important;
    }

    .cofi-ranking-header {
        padding: 25px 15px;
    }

    .cofi-ranking-card {
        padding: 15px;
    }

    .cofi-ranking-top {
        gap: 10px;
    }

    .cofi-ranking-name {
        font-size: 18px;
    }

    .cofi-ranking-position {
        font-size: 25px;
        min-width: 25px;
    }

    .cofi-ranking-score {
        font-size: 18px;
        padding: 8px;
    }
}

</style>
"""


@st.cache_data(ttl=300)
def obtener_rankings():
    """Consulta los rankings almacenados en la API."""

    response = requests.get(
        f"{API_URL}/rankings",
        timeout=60
    )

    response.raise_for_status()

    return response.json()


def mostrar_podio(cafeterias):
    """Muestra las tres primeras cafeterías."""

    if len(cafeterias) < 3:
        return

    st.html("""
        <div class="cofi-ranking-section">
            <h2>El podio COFI</h2>
            <p>Tres lugares que merece la pena descubrir</p>
        </div>
    """)

    columnas = st.columns(3, gap="medium")

    orden = [1, 0, 2]

    medallas = {
        1: "🥇",
        2: "🥈",
        3: "🥉"
    }

    for columna, indice in zip(columnas, orden):

        cafe = cafeterias[indice]

        posicion = cafe["position"]

        nombre = escape(str(cafe["name"]))

        afinidad = max(
            0, min(100, float(cafe["compatibility"]))
        )

        valoracion = float(
            cafe["valoracion_media"]
        )

        resenas = int(cafe["num_resenas"])

        clase = (
            "cofi-podium-card cofi-podium-winner"
            if posicion == 1
            else "cofi-podium-card"
        )

        with columna:
            st.html(f"""
                <div class="{clase}">
                    <div class="cofi-podium-medal">
                        {medallas[posicion]}
                    </div>

                    <div class="cofi-podium-name">
                        {nombre}
                    </div>

                    <div class="cofi-podium-score">
                        {afinidad:.0f}%
                    </div>

                    <div class="cofi-podium-details">
                        Afinidad con la categoría
                    </div>

                    <div class="cofi-podium-details">
                        ★ {valoracion:.1f}/5
                        · {resenas} reseñas
                    </div>
                </div>
            """)


def mostrar_cafeteria(cafe):
    """Muestra una tarjeta de la clasificación."""

    posicion = int(cafe["position"])

    nombre = escape(str(cafe["name"]))

    valoracion = float(cafe["valoracion_media"])

    resenas = int(cafe["num_resenas"])

    afinidad = max(
        0, min(100, float(cafe["compatibility"]))
    )

    explicacion = escape(str(cafe["explanation"]))

    st.html(f"""
        <div class="cofi-ranking-card">

            <div class="cofi-ranking-top">

                <div class="cofi-ranking-position">
                    {posicion:02d}
                </div>

                <div class="cofi-ranking-info">

                    <div class="cofi-ranking-name">
                        {nombre}
                    </div>

                    <div class="cofi-ranking-details">
                        ★ {valoracion:.1f}/5
                        · {resenas} reseñas
                    </div>

                </div>

                <div class="cofi-ranking-score">
                    {afinidad:.0f}%
                    <small>Afinidad IA</small>
                </div>

            </div>

            <div class="cofi-ranking-bar">
                <div class="cofi-ranking-bar-fill"
                     style="width: {afinidad}%">
                </div>
            </div>

            <div class="cofi-ranking-explanation">
                <strong>✦ ¿Por qué la recomienda COFI?</strong>
                <p>{explicacion}</p>
            </div>

        </div>
    """)


def mostrar_rankings():
    """Página principal de Rankings COFI."""

    st.html(CSS)

    with st.container(key="cofi_rankings"):

        st.html("""
            <div class="cofi-ranking-header">

                <span>✦ LA SELECCIÓN DE COFI ✦</span>

                <h1>Los favoritos de Madrid</h1>

                <p>
                    Mucho más que estrellas.
                    Descubre las cafeterías que destacan
                    según las experiencias reales de
                    quienes las han visitado.
                </p>

            </div>
        """)

        try:
            with st.spinner(
                "Descubriendo los favoritos de Madrid..."
            ):
                data = obtener_rankings()

        except (requests.RequestException, ValueError):
            st.warning(
                "Los rankings todavía no están disponibles. "
                "Comprueba la conexión con la API."
            )
            return

        rankings = data.get("rankings", {})

        if not rankings:
            st.info("Todavía no hay rankings disponibles.")
            return

        if (
            st.session_state.get("ranking_categoria")
            not in rankings
        ):
            st.session_state["ranking_categoria"] = next(
                iter(rankings)
            )

        st.html("""
            <div class="cofi-ranking-section">
                <h2>¿Qué te apetece descubrir?</h2>
                <p>Elige tu próxima experiencia</p>
            </div>
        """)

        columnas = st.columns(5)

        for indice, (category, info) in enumerate(
            rankings.items()
        ):

            with columnas[indice % 5]:

                activa = (
                    st.session_state["ranking_categoria"]
                    == category
                )

                if st.button(
                    f"{info['icono']} {info['titulo']}",
                    key=f"ranking_btn_{category}",
                    width="stretch",
                    type="primary" if activa else "secondary"
                ):
                    st.session_state[
                        "ranking_categoria"
                    ] = category

                    st.rerun()

        seleccion = st.session_state["ranking_categoria"]

        ranking = rankings[seleccion]

        cafeterias = ranking["cafeterias"]

        titulo = escape(str(ranking["titulo"]))

        descripcion = escape(str(ranking["descripcion"]))

        icono = escape(str(ranking["icono"]))

        st.html(f"""
            <div class="cofi-ranking-section">
                <h2>{icono} {titulo}</h2>
                <p>{descripcion}</p>
            </div>
        """)

        if not cafeterias:
            st.info(
                "No hemos encontrado suficientes evidencias "
                "para esta categoría."
            )
            return

        mostrar_podio(cafeterias)

        st.html("""
            <div class="cofi-ranking-section">
                <h2>La clasificación completa</h2>
                <p>
                    Una selección basada en experiencias reales
                </p>
            </div>
        """)

        for cafe in cafeterias:
            mostrar_cafeteria(cafe)

        fecha = escape(
            data.get("generated_at", "")[:10]
        )

        proveedor = (
            "NVIDIA"
            if data.get("provider") == "real"
            else "IA simulada"
        )

        st.html(f"""
            <div class="cofi-ranking-footer">

                <strong>
                    ✦ Elaborado con inteligencia artificial
                </strong>

                <br><br>

                COFI analiza reseñas reales y evalúa
                qué cafeterías encajan mejor con las
                características de cada categoría.

                <br>

                La afinidad representa la coincidencia
                con esos criterios, no una valoración
                universal ni una probabilidad.

                <br><br>

                Proveedor: {proveedor}
                · Actualización: {fecha}

            </div>
        """)
