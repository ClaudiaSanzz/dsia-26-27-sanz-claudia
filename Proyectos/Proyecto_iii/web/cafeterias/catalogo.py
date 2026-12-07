
"""Catálogo de todas las cafeterías de COFI."""

from pathlib import Path

import pandas as pd
import streamlit as st
from starter.rutas import ruta_dataset
from web.cliente_api import ClienteAPI


RAIZ = Path(__file__).resolve().parents[2]


@st.cache_data(ttl=600, show_spinner="Cargando cafeterías desde la API...")
def pedir_catalogo_api():
    """Pide el catálogo a la API. Devuelve (DataFrame, error)."""

    datos, error = ClienteAPI().obtener_catalogo()

    if error:
        return None, error

    return pd.DataFrame(datos["cafes"]), None


@st.cache_data
def cargar_catalogo_local():
    """Plan B: leer el CSV directamente si la API no responde."""

    columnas = [
        "itemId",
        "name",
        "city",
        "rating_cafeteria",
        "priceInterval",
        "categorias"
    ]

    df = pd.read_csv(
        ruta_dataset(),
        usecols=columnas,
        dtype={"itemId": str}
    )

    df = df.drop_duplicates("itemId").dropna(subset=["name"])

    return df.sort_values("name").reset_index(drop=True)


def cargar_catalogo():
    """Catálogo de cafeterías: primero la API y, si falla, el CSV."""

    df, error = pedir_catalogo_api()

    if df is not None and not df.empty:
        return df.sort_values("name").reset_index(drop=True)

    st.caption(
        f"⚠️ No se ha podido usar la API ({error}). "
        "Mostrando los datos leídos directamente del CSV."
    )

    return cargar_catalogo_local()


def formatear_valoracion(valor):
    """Convierte valoraciones como 35 a 3.5."""

    numero = pd.to_numeric(valor, errors="coerce")

    if pd.isna(numero):
        return "Sin valoración"

    if 5 < numero <= 50:
        numero /= 10

    if not 0 <= numero <= 5:
        return "Sin valoración"

    return f"★ {numero:.1f}/5"


def mostrar_tarjeta(cafe):
    """Muestra una cafetería y el acceso a su ficha."""

    item_id = str(cafe["itemId"])
    nombre = str(cafe["name"])

    ciudad = cafe["city"]
    precio = cafe["priceInterval"]

    valoracion = formatear_valoracion(
        cafe["rating_cafeteria"]
    )

    with st.container(border=True):

        st.subheader(nombre)

        st.caption(
            str(ciudad)
            if pd.notna(ciudad)
            else "Madrid"
        )

        st.write(valoracion)

        if pd.notna(precio):
            st.write(f"Precio: {precio}")

        if st.button(
            "Ver ficha técnica →",
            key=f"catalogo_{item_id}",
            width="stretch",
            type="primary"
        ):
            st.query_params["pagina"] = "ficha"
            st.query_params["id"] = item_id
            st.rerun()


def mostrar_catalogo():
    """Página con todas las cafeterías de COFI."""

    with st.container(key="cofi_pagina_catalogo"):

        if st.button("← Volver a cafeterías"):
            st.query_params["pagina"] = "explorar"

            if "id" in st.query_params:
                del st.query_params["id"]

            st.rerun()

        st.title("Descubre todas nuestras cafeterías ☕")

        st.write(
            "Explora las cafeterías de Madrid, "
            "encuentra tus favoritas y descubre "
            "toda su información."
        )

        cafeterias = cargar_catalogo()

        # Buscador por nombre
        busqueda = st.text_input(
            "Busca tu cafetería favorita",
            placeholder="Ejemplo: Café Comercial, La Bicicleta..."
        )

        if busqueda.strip():
            cafeterias = cafeterias[
                cafeterias["name"].str.contains(
                    busqueda.strip(),
                    case=False,
                    na=False,
                    regex=False
                )
            ]

        total = len(cafeterias)

        st.write(f"**{total} cafeterías encontradas**")

        if cafeterias.empty:
            st.info(
                "No hemos encontrado cafeterías "
                "con ese nombre."
            )
            return

        # Mostramos 12 cafeterías por página
        por_pagina = 12

        total_paginas = (
            total + por_pagina - 1
        ) // por_pagina

        pagina = st.selectbox(
            "Página",
            options=list(range(1, total_paginas + 1)),
            format_func=lambda numero: (
                f"Página {numero} de {total_paginas}"
            ),
            key="pagina_catalogo"
        )

        inicio = (pagina - 1) * por_pagina
        fin = inicio + por_pagina

        visibles = cafeterias.iloc[inicio:fin]

        # Tarjetas en tres columnas
        columnas = st.columns(3, gap="medium")

        for indice, (_, cafe) in enumerate(
            visibles.iterrows()
        ):
            with columnas[indice % 3]:
                mostrar_tarjeta(cafe)

        st.caption(
            f"Mostrando {inicio + 1}–"
            f"{min(fin, total)} de {total} cafeterías."
        )
