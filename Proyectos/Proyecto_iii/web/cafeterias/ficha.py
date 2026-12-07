"""Ficha técnica individual de las cafeterías de COFI.

La portada utiliza una ilustración generada por IA, no una foto del local.
Las reseñas y estadísticas se piden a la API (GET /cafes/<id>); si la API
no responde, se leen del CSV como plan B.
"""

import base64
import html
from pathlib import Path

import pandas as pd
import streamlit as st
from starter.rutas import ruta_dataset
from web.cliente_api import ClienteAPI


RAIZ = Path(__file__).resolve().parents[2]


@st.cache_data(ttl=600, show_spinner="Cargando la ficha desde la API...")
def pedir_ficha_api(item_id):
    """Pide la ficha a la API (GET /cafes/<id>). Devuelve (ficha, error)."""

    return ClienteAPI().obtener_cafe(item_id)


def ficha_local(item_id):
    """Plan B: construir la ficha desde el CSV si la API no responde."""

    datos = cargar_datos()
    reviews = datos[datos["itemId"] == str(item_id)]

    if reviews.empty:
        return None

    numero, media = obtener_estadisticas(reviews)

    return {
        "cafe": reviews.iloc[0].to_dict(),
        "stats": {
            "reviews": int(numero),
            "media": None if pd.isna(media) else float(media),
        },
        "reviews": [
            {"rating": valorar(r["rating_review"]), "texto": r["texto_review"]}
            for r in obtener_resenas(reviews)
        ],
    }


def cargar_ficha(item_id):
    """Ficha de una cafetería: primero la API y, si falla, el CSV."""

    ficha, error = pedir_ficha_api(str(item_id))

    if ficha is not None:
        return ficha

    if error and "no encontrada" in error.lower():
        return None

    st.caption(
        f"⚠️ No se ha podido usar la API ({error}). "
        "Mostrando los datos leídos directamente del CSV."
    )

    return ficha_local(item_id)


@st.cache_data
def cargar_datos():
    """Carga los datos de las cafeterías y sus reseñas (solo plan B)."""
    ruta = ruta_dataset()

    columnas = [
        "itemId", "name", "city", "priceInterval",
        "url_cafeteria", "rating_cafeteria", "categorias",
        "reviewId", "rating_review", "texto_review",
    ]
    return pd.read_csv(ruta, usecols=columnas, dtype={"itemId": str})


def limpiar(valor):
    """Prepara un valor del CSV para insertarlo en HTML."""
    if valor is None or pd.isna(valor) or not str(valor).strip():
        return "No disponible"
    return html.escape(str(valor).strip())


def valorar(valor):
    """Normaliza puntuaciones como 35 a 3.5 sobre 5."""
    numero = pd.to_numeric(valor, errors="coerce")
    if pd.isna(numero):
        return None
    if 5 < numero <= 50:
        numero /= 10
    if not 0 <= numero <= 5:
        return None
    return float(numero)


def formato_valoracion(valor):
    numero = valorar(valor)
    return f"{numero:.1f}/5" if numero is not None else "No disponible"


@st.cache_data
def foto_generada():
    """Carga la única portada generada por IA, incluida en static."""
    ruta = RAIZ / "static" / "cafeterias" / "portada ficha.png"
    if not ruta.is_file():
        return None
    imagen = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{imagen}"


def obtener_resenas(reviews):
    """Selecciona dos reseñas distintas del dataset con texto suficiente."""
    resenas = reviews.dropna(subset=["texto_review"]).copy()
    resenas["texto_review"] = resenas["texto_review"].astype(str).str.strip()
    resenas = resenas[resenas["texto_review"].str.len() >= 40]
    resenas = resenas.drop_duplicates(subset=["texto_review"])
    return resenas.head(2).to_dict(orient="records")


def obtener_estadisticas(reviews):
    numero = reviews["reviewId"].nunique()
    valoraciones = reviews["rating_review"].apply(valorar)
    media = pd.to_numeric(valoraciones, errors="coerce").mean()
    return numero, media


def mostrar_portada(cafe, stats):
    """Muestra una sola imagen ilustrativa, nombre y valoración."""
    nombre = limpiar(cafe["name"])
    ciudad = limpiar(cafe["city"])
    numero = stats["reviews"]
    valoracion = formato_valoracion(cafe["rating_cafeteria"])
    foto = foto_generada()

    if foto:
        st.html(f"""
        <div class="cofi-ficha-hero">
            <img src="{foto}" alt="Ilustración de cafetería generada por IA">
            <span class="cofi-ficha-aviso">
                Imagen generada por IA · No representa el local real
            </span>
        </div>
        """)

    st.html(f"""
    <div class="cofi-ficha-presentacion">
        <div>
            <span class="cofi-ficha-etiqueta">DESCUBRE COFI</span>
            <h1>{nombre}</h1>
            <p>⌖ {ciudad}, España</p>
        </div>
        <div class="cofi-ficha-valoracion">
            <strong>★ {valoracion}</strong>
            <span>{numero} reseñas en nuestro dataset</span>
        </div>
    </div>
    """)


def mostrar_informacion(cafe):
    ciudad = limpiar(cafe["city"])
    precio = limpiar(cafe["priceInterval"])
    categorias = limpiar(cafe["categorias"])

    st.html(f"""
    <section class="cofi-ficha-seccion">
        <h2>Un poquito sobre este lugar</h2>
        <p>Descubre la información que hemos recopilado sobre esta cafetería.</p>
        <div class="cofi-ficha-datos">
            <div class="cofi-ficha-dato">
                <span>⌖</span><small>UBICACIÓN</small><strong>{ciudad}</strong>
            </div>
            <div class="cofi-ficha-dato">
                <span>€</span><small>PRECIOS</small><strong>{precio}</strong>
            </div>
            <div class="cofi-ficha-dato">
                <span>☕</span><small>TIPO DE LOCAL</small><strong>Cafetería</strong>
            </div>
        </div>
    </section>
    <section class="cofi-ficha-seccion">
        <h2>¿Qué puedes encontrar aquí?</h2>
        <div class="cofi-ficha-categorias">{categorias}</div>
    </section>
    """)


def mostrar_estadisticas(stats):
    numero, media = stats["reviews"], stats["media"]
    media_texto = f"{media:.1f}/5" if media is not None else "No disponible"

    st.html(f"""
    <section class="cofi-ficha-seccion">
        <h2>La opinión de quienes la visitaron</h2>
        <p>Analizamos reseñas reales para ayudarte a encontrar tu cafetería ideal.</p>
        <div class="cofi-ficha-opiniones">
            <div>
                <strong>{numero}</strong>
                <span>Reseñas únicas analizadas</span>
            </div>
            <div>
                <strong>★ {media_texto}</strong>
                <span>Valoración media de las reseñas</span>
            </div>
        </div>
    </section>
    """)


def mostrar_dos_resenas(resenas):
    """Muestra dos fragmentos de opiniones reales del dataset."""
    st.html("""
    <section class="cofi-ficha-seccion">
        <h2>Lo que dicen nuestros coffee lovers</h2>
        <p>Dos experiencias compartidas por visitantes de esta cafetería.</p>
    </section>
    """)
    if not resenas:
        st.info("Todavía no tenemos reseñas disponibles.")
        return

    columnas = st.columns(2, gap="medium")
    for columna, resena in zip(columnas, resenas):
        texto = str(resena["texto"]).strip()
        if len(texto) > 280:
            texto = texto[:280].rsplit(" ", 1)[0] + "..."
        texto = html.escape(texto)
        puntuacion = formato_valoracion(resena["rating"])
        with columna:
            st.html(f"""
            <div class="cofi-ficha-resena">
                <div class="cofi-ficha-resena-superior">
                    <span>★ {puntuacion}</span>
                    <small>Opinión de visitante</small>
                </div>
                <p>“{texto}”</p>
            </div>
            """)


def mostrar_ubicacion(cafe):
    """Enlace a la ficha original para información actualizada."""
    st.html("""
    <section class="cofi-ficha-seccion">
        <h2>Encuentra tu próximo café</h2>
        <p>Consulta la dirección exacta, cómo llegar y los horarios en la ficha original.</p>
        <div class="cofi-ficha-localizacion">
            <div>
                <span>⌖</span>
                <div><strong>Dirección</strong><p>Consultar en TripAdvisor</p></div>
            </div>
            <div>
                <span>◷</span>
                <div><strong>Horario de apertura</strong><p>Consultar horario actualizado</p></div>
            </div>
        </div>
    </section>
    """)
    url = cafe.get("url_cafeteria")
    if isinstance(url, str) and url.startswith("https://www.tripadvisor.com/"):
        st.link_button("Ver cafetería en TripAdvisor ↗", url, width="stretch")


def mostrar_registro():
    """Registro de demostración sin almacenamiento permanente."""
    st.html("""
    <div class="cofi-ficha-comunidad">
        <h2>Forma parte de nuestra comunidad ☕</h2>
        <p>Comparte tus cafeterías favoritas y ayuda a otros amantes del café a encontrar su rincón ideal.</p>
    </div>
    """)
    usuario = st.session_state.get("cofi_usuario_demo")
    if usuario:
        st.success(f"¡Bienvenido/a a COFI, {usuario}!")
        if st.button("Cerrar sesión", key="cerrar_sesion_ficha"):
            del st.session_state["cofi_usuario_demo"]
            st.rerun()
        return True

    with st.form("cofi_registro_ficha"):
        nombre = st.text_input("Tu nombre", placeholder="Introduce tu nombre")
        registrar = st.form_submit_button(
            "Registrarme gratis", type="primary", width="stretch"
        )
    if registrar:
        if nombre.strip():
            st.session_state["cofi_usuario_demo"] = nombre.strip()
            st.rerun()
        else:
            st.warning("Introduce tu nombre para continuar.")

    st.caption(
        "Registro de demostración: no se crean cuentas reales "
        "ni se guardan datos permanentemente."
    )
    return False


def mostrar_votacion(item_id, registrado):
    """Valoración local de demostración."""
    if not registrado:
        return
    st.html("""
    <section class="cofi-ficha-seccion">
        <h2>¿Qué te ha parecido esta cafetería?</h2>
        <p>Comparte tu experiencia con COFI.</p>
    </section>
    """)
    with st.form(f"cofi_votacion_{item_id}"):
        cafe = st.slider("Calidad del café", 1, 10, 7)
        ambiente = st.slider("Ambiente", 1, 10, 7)
        servicio = st.slider("Servicio", 1, 10, 7)
        enviar = st.form_submit_button(
            "Guardar mi valoración", type="primary", width="stretch"
        )
    if enviar:
        if "cofi_votos_demo" not in st.session_state:
            st.session_state["cofi_votos_demo"] = {}
        st.session_state["cofi_votos_demo"][str(item_id)] = {
            "cafe": cafe, "ambiente": ambiente, "servicio": servicio
        }
        st.success("¡Gracias! Tu valoración se ha guardado en esta sesión de prueba.")


def mostrar_ficha(item_id):
    """Construye una ficha completa con una foto IA y dos reseñas reales."""
    ficha = cargar_ficha(item_id)
    if not ficha:
        st.warning("No hemos encontrado esta cafetería.")
        return

    cafe = ficha["cafe"]
    stats = ficha["stats"]
    with st.container(key="cofi_pagina_ficha"):
        if st.button("← Volver a cafeterías"):
            st.query_params.clear()
            st.query_params["pagina"] = "explorar"
            st.rerun()

        mostrar_portada(cafe, stats)
        izquierda, derecha = st.columns([1.65, 1], gap="large")
        with izquierda:
            mostrar_informacion(cafe)
            mostrar_estadisticas(stats)
        with derecha:
            mostrar_ubicacion(cafe)

        mostrar_dos_resenas(ficha["reviews"])
        registrado = mostrar_registro()
        mostrar_votacion(item_id, registrado)
