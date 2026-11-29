
"""Página de exploración de cafeterías de COFI."""

import base64
import html
from pathlib import Path

import streamlit as st

from starter.recommender import CafeRecommender
from web.cafeterias.cliente_api import ClienteAPI
from web.cafeterias.resultados import mostrar_resultados
from web.cafeterias.match import mostrar_match


RAIZ = Path(__file__).resolve().parents[2]


ICONOS = {
    "focus": """
        <svg viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.6"
             stroke-linecap="round" stroke-linejoin="round">
            <rect x="4" y="4" width="16" height="12" rx="1.5"/>
            <path d="M2 20h20l-2-4H4l-2 4z"/>
        </svg>
    """,
    "social": """
        <svg viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.6"
             stroke-linecap="round" stroke-linejoin="round">
            <circle cx="9" cy="7" r="3"/>
            <circle cx="18" cy="8" r="2.5"/>
            <path d="M2 20v-2a7 7 0 0 1 14 0v2"/>
            <path d="M17 14a5 5 0 0 1 5 5v1"/>
        </svg>
    """,
    "trendy": """
        <svg viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.6"
             stroke-linecap="round" stroke-linejoin="round">
            <path d="M4 17C2 12 7 5 12 5s10 7 8 12"/>
            <path d="M4 17c3 3 6 3 8 0 2 3 5 3 8 0"/>
            <path d="M12 5v12M8 7l2 9M16 7l-2 9"/>
        </svg>
    """,
    "surprise": """
        <svg viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.6"
             stroke-linecap="round" stroke-linejoin="round">
            <path d="m9 2 1.8 5.2L16 9l-5.2 1.8L9 16l-1.8-5.2L2 9l5.2-1.8L9 2z"/>
            <path d="m18 13 1.2 3.8L23 18l-3.8 1.2L18 23l-1.2-3.8L13 18l3.8-1.2L18 13z"/>
        </svg>
    """
}


MODOS = [
    {
        "id": "focus",
        "titulo": "Para estudiar",
        "descripcion": (
            "Cafeterías tranquilas, con buen ambiente, "
            "enchufes y Wi-Fi."
        ),
        "imagen": "estudiar.jpg",
        "alternativa": "03.jpg"
    },
    {
        "id": "social",
        "titulo": "Plan social",
        "descripcion": (
            "Cafeterías acogedoras para charlar, "
            "ponerse al día y compartir un café."
        ),
        "imagen": "social.jpg",
        "alternativa": "06.jpg"
    },
    {
        "id": "trendy",
        "titulo": "Brunch & relax",
        "descripcion": (
            "Un buen brunch, ambiente relajado "
            "y tiempo sin prisas."
        ),
        "imagen": "brunch.jpg",
        "alternativa": "07.jpg"
    },
    {
        "id": "surprise",
        "titulo": "Déjate sorprender",
        "descripcion": (
            "Descubre cafeterías especiales, "
            "diferentes y con mucho encanto."
        ),
        "imagen": "sorpresa.jpg",
        "alternativa": "08.jpg"
    }
]


ETIQUETAS = {
    "quiet": "Ambiente tranquilo",
    "work": "Ideal para estudiar o trabajar",
    "chat": "Buen ambiente para conversar",
    "friends": "Perfecto para ir con amigos",
    "coffee": "Matcha y bebidas especiales",
    "brunch": "Brunch y comida",
    "original": "Cafeterías originales",
    "hidden": "Rincones escondidos"
}


def cargar_imagen(modo):
    """Carga la foto de cada plan."""

    ruta = RAIZ / "static" / "cafeterias" / modo["imagen"]

    if not ruta.is_file():
        ruta = RAIZ / "static" / "galeria" / modo["alternativa"]

    if not ruta.is_file():
        return ""

    contenido = base64.b64encode(
        ruta.read_bytes()
    ).decode("ascii")

    return f"data:image/jpeg;base64,{contenido}"


def mostrar_encabezado():
    """Título de la página."""

    st.html("""
    <div class="explorar-encabezado">
        <h1>Encuentra tu cafetería ideal</h1>
        <p>
            Elige el tipo de plan de café que te apetece hoy
            y descubre cafeterías de Madrid que encajan contigo.
        </p>
    </div>
    """)


def mostrar_tarjetas():
    """Muestra los cuatro planes con fotografías."""

    modo_actual = st.query_params.get("modo")
    columnas = st.columns(4, gap="medium")

    for columna, modo in zip(columnas, MODOS):
        imagen = cargar_imagen(modo)

        seleccionado = (
            "explorar-seleccionado"
            if modo_actual == modo["id"]
            else ""
        )

        titulo = html.escape(modo["titulo"])
        descripcion = html.escape(modo["descripcion"])

        tarjeta = f"""
        <a class="explorar-tarjeta {seleccionado}"
           href="?pagina=explorar&amp;modo={modo['id']}">

            <div class="explorar-foto">
                <img src="{imagen}" alt="{titulo}">
            </div>

            <div class="explorar-tarjeta-texto">

                <div class="explorar-tarjeta-cabecera">
                    <div class="explorar-icono">
                        {ICONOS[modo["id"]]}
                    </div>
                    <h3>{titulo}</h3>
                </div>

                <p>{descripcion}</p>

                <span class="explorar-flecha">→</span>
            </div>
        </a>
        """

        with columna:
            st.html(tarjeta)

    return modo_actual


def mostrar_buscador(modo):
    """Busca cafeterías según las preferencias elegidas."""

    opciones = CafeRecommender().options.get(modo, {})

    etiquetas = {
        ETIQUETAS.get(codigo, codigo): codigo
        for codigo in opciones
    }

    izquierda, centro, derecha = st.columns([1, 8, 1])

    with centro:
        with st.form("form_busqueda_cafeterias"):

            preferencias = st.multiselect(
                "¿Qué valoras más?",
                options=list(etiquetas.keys()),
                placeholder="Selecciona tus preferencias"
            )

            texto = st.text_input(
                "¿Buscas algo más concreto?",
                placeholder=(
                    "Ejemplo: matcha, enchufes, terraza, Chamberí..."
                )
            )

            espacio1, boton, espacio2 = st.columns(
                [1.4, 1.2, 1.4]
            )

            with boton:
                buscar = st.form_submit_button(
                    "Encontrar mi cafetería",
                    type="primary",
                    use_container_width=True
                )

    if buscar:

        seleccionadas = [
            etiquetas[etiqueta]
            for etiqueta in preferencias
        ]

        if not seleccionadas and not texto.strip():
            st.warning(
                "Selecciona alguna preferencia o escribe "
                "qué cafetería buscas."
            )
            return

        with st.spinner("Buscando tu cafetería ideal..."):
            cliente = ClienteAPI()

            if texto.strip():
                descripcion = {
                    "focus": "para estudiar o trabajar",
                    "social": "para quedar con amigos",
                    "trendy": "para disfrutar de un brunch",
                    "surprise": "para descubrir algo diferente"
                }.get(modo, "")

                busqueda = (
                    f"Busco una cafetería {descripcion}. "
                    f"Preferencias: {', '.join(preferencias)}. "
                    f"Además: {texto.strip()}."
                )

                resultado = cliente.recomendar(
                    modo=modo,
                    texto=busqueda
                )

            else:
                resultado = cliente.recomendar(
                    modo=modo,
                    preferencias=seleccionadas
                )

        st.session_state["cofi_resultados"] = resultado
        st.session_state["cofi_modo_resultados"] = modo


def mostrar_acceso_catalogo():
    """Botón para consultar todas las fichas técnicas."""

    st.divider()

    st.html("""
    <div style="text-align:center; margin:18px 0;">
        <h3 style="color:#402A23;">
            ¿Prefieres explorar por tu cuenta?
        </h3>
        <p style="color:#866A57;">
            Descubre todas nuestras cafeterías
            y consulta sus fichas técnicas.
        </p>
    </div>
    """)

    izquierda, centro, derecha = st.columns([1, 2, 1])

    with centro:
        if st.button(
            "☕ Ver todas las cafeterías",
            key="ver_todas_cafeterias",
            type="primary",
            use_container_width=True
        ):
            st.query_params["pagina"] = "catalogo"
            st.rerun()


def mostrar_explorar():
    """Construye la página Cafeterías."""

    with st.container(key="cofi_pagina_cafeterias"):
        mostrar_encabezado()

        # Conservamos las cuatro tarjetas originales
        modo = mostrar_tarjetas()

        if modo in ["focus", "social", "trendy", "surprise"]:

            mostrar_match(modo)

        mostrar_resultados()

        # Acceso al catálogo de fichas técnicas
        mostrar_acceso_catalogo()