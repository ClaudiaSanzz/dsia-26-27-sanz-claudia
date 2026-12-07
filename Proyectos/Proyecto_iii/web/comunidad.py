
"""Club COFI: comunidad, reseñas y recompensas."""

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

.st-key-cofi_club {
    max-width: 1200px;
    width: 90%;
    margin: 30px auto 60px auto !important;
    padding: 0 15px;
    box-sizing: border-box;
}

.club-header {
    background: linear-gradient(
        135deg, #F2E3D2, #FBF5EC
    );
    border: 1px solid #DCC3AA;
    border-radius: 25px;
    padding: 40px 25px;
    text-align: center;
    margin-bottom: 20px;
}

.club-header span {
    color: #914811;
    font-size: 12px;
    letter-spacing: 3px;
    font-weight: 700;
}

.club-header h1 {
    font-family: Georgia, serif;
    color: #593D2C;
    font-size: clamp(30px, 4vw, 44px);
    font-weight: 400;
    margin: 15px 0;
}

.club-header p {
    color: #866B57;
    max-width: 700px;
    margin: auto;
    font-size: 16px;
    line-height: 1.7;
}

.club-section {
    text-align: center;
    margin: 25px 0 15px;
}

.club-section h2 {
    color: #593D2C;
    font-family: Georgia, serif;
    font-weight: 400;
    font-size: 28px;
}

.club-section p {
    color: #866B57;
    font-size: 15px;
}

.club-level {
    border: 1px solid #DCC3AA;
    border-radius: 20px;
    padding: 24px;
    min-height: 320px;
    color: #593D2C;
    box-sizing: border-box;
    box-shadow: 0 5px 15px rgba(89,61,44,0.04);
}

.club-level-label {
    color: #95613A;
    font-size: 12px;
    letter-spacing: 1px;
}

.club-level h3 {
    color: #713A14;
    font-size: 22px;
    margin: 20px 0 12px;
}

.club-level-points {
    color: #914811;
    font-size: 15px;
    font-weight: 700;
}

.club-level p {
    font-size: 14px;
    line-height: 1.8;
}

.club-level hr {
    border: 0;
    border-top: 1px solid #D2BAA2;
    margin: 20px 0;
}

.club-profile {
    background: #FCF8F1;
    border: 1px solid #DCC3AA;
    border-radius: 24px;
    padding: 30px;
    margin: 20px 0;
}

.club-profile h2 {
    color: #593D2C;
    font-family: Georgia, serif;
    font-weight: 400;
    margin: 0 0 10px;
}

.club-profile-level {
    display: inline-block;
    background: #EBD5BC;
    color: #914811;
    border-radius: 20px;
    padding: 8px 18px;
    font-size: 14px;
    font-weight: 600;
}

.club-metrics {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
    margin: 25px 0;
}

.club-metric {
    background: #F3E7D9;
    border-radius: 16px;
    text-align: center;
    padding: 22px;
}

.club-metric strong {
    color: #914811;
    font-size: 38px;
    display: block;
}

.club-metric span {
    color: #866B57;
    font-size: 14px;
}

.club-progress-label {
    color: #593D2C;
    font-size: 14px;
}

.club-progress {
    background: #EBDDD0;
    height: 10px;
    border-radius: 20px;
    overflow: hidden;
    margin: 15px 0;
}

.club-progress-fill {
    background: linear-gradient(
        90deg, #C79B75, #914811
    );
    height: 100%;
    border-radius: 20px;
}

.club-reward {
    background: #EEDDCB;
    color: #914811;
    border: 1px solid #DCC3AA;
    border-radius: 15px;
    padding: 18px;
    text-align: center;
    margin: 15px 0;
}

.club-review {
    background: #FCF8F1;
    border: 1px solid #DCC3AA;
    border-radius: 16px;
    padding: 22px;
    margin: 12px 0;
}

.club-review h3 {
    color: #593D2C;
    font-family: Georgia, serif;
    font-size: 22px;
}

.club-review-stars {
    color: #B77C43;
    font-size: 21px;
}

.club-review p {
    color: #796858;
    line-height: 1.8;
    overflow-wrap: anywhere;
}

.club-review-date {
    color: #A58B75;
    font-size: 12px;
}

.club-review-points {
    color: #914811;
    font-weight: 700;
    font-size: 14px;
}

.st-key-cofi_club div[data-testid="stButton"] button,
.st-key-cofi_club div[data-testid="stFormSubmitButton"] button {
    background: #914811;
    color: white;
    border: 1px solid #914811;
    border-radius: 30px;
    min-height: 48px;
    transition: all 0.2s ease;
}

.st-key-cofi_club div[data-testid="stButton"] button:hover,
.st-key-cofi_club div[data-testid="stFormSubmitButton"] button:hover {
    background: #713A14;
    color: white;
    border-color: #713A14;
}

.st-key-cofi_club div[data-testid="stForm"] {
    background: #FCF8F1;
    border: 1px solid #DCC3AA;
    border-radius: 22px;
    padding: 25px;
}

@media (max-width: 600px) {
    .st-key-cofi_club {
        width: 96%;
        padding: 0 5px;
    }

    .club-profile {
        padding: 18px;
    }

    .club-level {
        min-height: auto;
    }
}

</style>
"""


LEVELS = [
    {
        "name": "Coffee Lover",
        "points": "0 - 199 puntos",
        "color": "#F5E7D1",
        "description": (
            "¡Tu aventura cafetera comienza aquí! "
            "Descubre rincones increíbles y empieza "
            "a dejar tu huella."
        ),
        "reward": "Acceso a sorteos básicos."
    },
    {
        "name": "Coffee Explorer",
        "points": "200 - 499 puntos",
        "color": "#EADDC6",
        "description": (
            "Comparte tus descubrimientos y ayuda "
            "a otros a encontrar auténticas joyas cafeteras."
        ),
        "reward": "Sorteos y descuentos en cafeterías colaboradoras."
    },
    {
        "name": "Coffee Master",
        "points": "500 - 1000 puntos",
        "color": "#DED1C1",
        "description": (
            "Tu criterio marca la diferencia. "
            "Tus recomendaciones inspiran a la comunidad."
        ),
        "reward": "Sorteos exclusivos y eventos de COFI."
    },
    {
        "name": "Coffee Legend",
        "points": "Más de 1000 puntos",
        "color": "#D4C1AC",
        "description": (
            "Has llegado a la élite del café. "
            "Tus opiniones marcan tendencia."
        ),
        "reward": "Promociones VIP."
    }
]


def consultar_api(method, endpoint, data=None):

    token = st.session_state.get("cofi_token")

    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:

        response = requests.request(
            method,
            f"{API_URL}/community/{endpoint}",
            json=data,
            headers=headers,
            timeout=30
        )

        result = response.json()

        if not response.ok:
            return None, result.get(
                "error",
                "No se pudo completar la operación"
            )

        return result, None

    except (requests.RequestException, ValueError):
        return None, "No se pudo conectar con COFI"


def mostrar_niveles():

    st.html("""
        <div class="club-section">
            <h2>Sistema de puntos y niveles</h2>

            <p>
                Cada reseña suma
                <strong>50 puntos</strong>.
                Comparte tus cafeterías favoritas
                y crece con la comunidad.
            </p>
        </div>
    """)

    columns = st.columns(4, gap="medium")

    for index, (column, level) in enumerate(
        zip(columns, LEVELS), start=1
    ):

        with column:

            st.html(f"""
                <div class="club-level"
                     style="background:{level['color']}">

                    <div class="club-level-label">
                        NIVEL {index:02d}
                    </div>

                    <h3>{level['name']}</h3>

                    <div class="club-level-points">
                        {level['points']}
                    </div>

                    <p>{level['description']}</p>

                    <hr>

                    <strong>Tu recompensa</strong>

                    <p>{level['reward']}</p>

                </div>
            """)

    st.caption(
        "Los sorteos, descuentos y promociones son "
        "beneficios previstos para futuras colaboraciones."
    )


def mostrar_acceso():

    st.html("""
        <div class="club-section">
            <h2>Forma parte de Club COFI</h2>
            <p>Tu próxima aventura cafetera empieza aquí.</p>
        </div>
    """)

    left, center, right = st.columns([1, 2, 1])

    with center:

        login_tab, register_tab = st.tabs([
            "Iniciar sesión",
            "Registrarse"
        ])

        with login_tab:

            with st.form("cofi_login"):

                email = st.text_input(
                    "Correo electrónico"
                )

                password = st.text_input(
                    "Contraseña",
                    type="password"
                )

                submit = st.form_submit_button(
                    "Entrar en Club COFI",
                    width="stretch"
                )

                if submit:

                    result, error = consultar_api(
                        "POST",
                        "login",
                        {
                            "email": email,
                            "password": password
                        }
                    )

                    if error:
                        st.error(error)
                    else:
                        st.session_state[
                            "cofi_token"
                        ] = result["token"]

                        st.rerun()

        with register_tab:

            with st.form("cofi_register"):

                name = st.text_input("Tu nombre")

                email = st.text_input(
                    "Correo electrónico"
                )

                password = st.text_input(
                    "Crea tu contraseña",
                    type="password"
                )

                st.caption(
                    "Mínimo 8 caracteres."
                )

                submit = st.form_submit_button(
                    "Unirme a Club COFI",
                    width="stretch"
                )

                if submit:

                    result, error = consultar_api(
                        "POST",
                        "register",
                        {
                            "name": name,
                            "email": email,
                            "password": password
                        }
                    )

                    if error:
                        st.error(error)
                    else:
                        st.session_state[
                            "cofi_token"
                        ] = result["token"]

                        st.rerun()


def mostrar_perfil(profile):

    name = escape(str(profile["name"]))

    level = escape(str(profile["level"]))

    points = int(profile["points"])

    reviews = int(profile["total_reviews"])

    if points < 200:
        next_level = "Coffee Explorer"
        target = 200

    elif points < 500:
        next_level = "Coffee Master"
        target = 500

    elif points <= 1000:
        next_level = "Coffee Legend"
        target = 1050

    else:
        next_level = "Nivel máximo"
        target = points

    progress = min(
        100,
        points / target * 100
    )

    remaining = max(
        0,
        target - points
    )

    st.html(f"""
        <div class="club-profile">

            <h2>☕ Hola, {name}</h2>

            <div class="club-profile-level">
                {level}
            </div>

            <div class="club-metrics">

                <div class="club-metric">
                    <strong>{points}</strong>
                    <span>Puntos COFI</span>
                </div>

                <div class="club-metric">
                    <strong>{reviews}</strong>
                    <span>Reseñas publicadas</span>
                </div>

            </div>

            <div class="club-progress-label">
                Próximo nivel: <strong>{next_level}</strong>
            </div>

            <div class="club-progress">

                <div class="club-progress-fill"
                     style="width:{progress}%">
                </div>

            </div>

            <div class="club-progress-label">
                Te faltan {remaining} puntos.
            </div>

        </div>
    """)


@st.cache_data(ttl=600)
def obtener_cafeterias():

    response = requests.get(
        f"{API_URL}/community/cafes",
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def mostrar_formulario_resena():

    st.html("""
        <div class="club-section">
            <h2>Comparte tu experiencia</h2>

            <p>
                Tu opinión puede ayudar a alguien
                a descubrir su cafetería favorita.
            </p>
        </div>
    """)

    try:
        cafes = obtener_cafeterias()

    except (requests.RequestException, ValueError):

        st.warning(
            "No se pudo cargar el catálogo de cafeterías."
        )

        return

    if not cafes:
        st.info("No hay cafeterías disponibles.")
        return

    catalog = {
        cafe["itemId"]: cafe["name"]
        for cafe in cafes
    }

    with st.form("cofi_review"):

        cafe_id = st.selectbox(
            "¿Dónde has estado?",
            options=list(catalog),
            format_func=lambda item: catalog[item],
            index=None,
            placeholder="Busca una cafetería..."
        )

        rating = st.radio(
            "¿Cómo valorarías tu experiencia?",
            options=[1, 2, 3, 4, 5],
            index=4,
            horizontal=True,
            format_func=lambda n: "★" * n
        )

        text = st.text_area(
            "Cuéntanos qué te ha parecido",
            placeholder=(
                "El ambiente, el café, la decoración, "
                "el precio, la atención... "
                "¡Queremos conocer tu experiencia!"
            ),
            height=150,
            max_chars=3000
        )

        st.html("""
            <div class="club-reward">
                ✦ Publica tu reseña y consigue
                <strong>50 puntos COFI</strong>
            </div>
        """)

        submit = st.form_submit_button(
            "Publicar mi reseña",
            width="stretch"
        )

        if submit:

            if cafe_id is None:
                st.warning("Selecciona una cafetería.")
                return

            result, error = consultar_api(
                "POST",
                "reviews",
                {
                    "cafe_id": cafe_id,
                    "rating": rating,
                    "text": text
                }
            )

            if error:
                st.warning(error)

            else:

                st.session_state[
                    "cofi_review_success"
                ] = True

                st.rerun()


def mostrar_historial(profile):

    st.html("""
        <div class="club-section">
            <h2>Tu diario cafetero</h2>

            <p>Todos los rincones en los que has dejado tu huella.</p>
        </div>
    """)

    if not profile["reviews"]:

        st.info(
            "Todavía no has publicado ninguna reseña."
        )

        return

    for review in profile["reviews"]:

        name = escape(
            str(review["cafe_name"])
        )

        text = escape(
            str(review["text"])
        )

        stars = "★" * int(
            review["rating"]
        )

        date = escape(
            review["created_at"][:10]
        )

        st.html(f"""
            <div class="club-review">

                <h3>{name}</h3>

                <div class="club-review-stars">
                    {stars}
                </div>

                <p>{text}</p>

                <div class="club-review-date">
                    {date}
                </div>

                <div class="club-review-points">
                    +50 puntos COFI
                </div>

            </div>
        """)


def mostrar_club():

    st.html(CSS)

    with st.container(key="cofi_club"):

        st.html("""
            <div class="club-header">

                <span>✦ CLUB COFI ✦</span>

                <h1>
                    Tu pasión por el café tiene recompensa
                </h1>

                <p>
                    Descubre nuevos rincones, comparte tus
                    experiencias y forma parte de una comunidad
                    que disfruta tanto del café como tú.
                </p>

            </div>
        """)

        if not st.session_state.get("cofi_token"):

            mostrar_niveles()
            mostrar_acceso()

            return

        profile, error = consultar_api(
            "GET",
            "profile"
        )

        if error:

            st.warning(error)

            if st.button("Volver a iniciar sesión"):

                st.session_state.pop(
                    "cofi_token", None
                )

                st.rerun()

            return

        if st.session_state.pop(
            "cofi_review_success", False
        ):

            st.success(
                "¡Gracias por compartir tu experiencia! "
                "Has conseguido 50 puntos COFI."
            )

            st.balloons()

        mostrar_perfil(profile)

        profile_tab, review_tab, levels_tab = st.tabs([
            "Mi diario cafetero",
            "Escribir una reseña",
            "Puntos y recompensas"
        ])

        with profile_tab:
            mostrar_historial(profile)

        with review_tab:
            mostrar_formulario_resena()

        with levels_tab:
            mostrar_niveles()

        if st.button(
            "Cerrar sesión",
            key="cofi_logout"
        ):

            consultar_api("POST", "logout")

            st.session_state.pop(
                "cofi_token", None
            )

            st.rerun()
