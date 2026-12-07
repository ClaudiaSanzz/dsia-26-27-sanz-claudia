"""COFI - Aplicación web del Proyecto III.

El dashboard conecta los módulos de la interfaz.
Los modelos y la lógica de IA se ejecutan en la API Flask.
"""

import streamlit as st
from dotenv import load_dotenv

# Cargamos el .env antes de importar las páginas, porque varias leen
# API_URL al importarse. Si API_URL ya viene del entorno (Docker,
# Render...), load_dotenv no la sobrescribe.
load_dotenv()

from web.cafeterias.ficha import mostrar_ficha
from web.cafeterias.catalogo import mostrar_catalogo
from web.estilos import aplicar_estilo
from web.navegacion import mostrar_menu
from web.inicio import mostrar_inicio
from web.cafeterias.explorar import mostrar_explorar
from web.rankings import mostrar_rankings
from web.blog import mostrar_blog
from web.opinion import mostrar_opinion
from web.comunidad import mostrar_club
from web.monitorizacion import mostrar_monitorizacion


def mostrar_pagina_ficha():
    """Muestra la ficha técnica de una cafetería."""

    item_id = st.query_params.get("id")

    if item_id:
        mostrar_ficha(item_id)
    else:
        st.warning("Selecciona una cafetería.")


def main():
    """Inicia la aplicación web de COFI."""

    st.set_page_config(
        page_title="COFI · Tu café, tu momento",
        page_icon="☕",
        layout="wide"
    )

    aplicar_estilo()
    mostrar_menu()

    paginas = {
        "inicio": mostrar_inicio,
        "explorar": mostrar_explorar,
        "catalogo": mostrar_catalogo,
        "ficha": mostrar_pagina_ficha,
        "ranking": mostrar_rankings,
        "blog": mostrar_blog,
        "opinion": mostrar_opinion,
        "comunidad": mostrar_club,
        "estado": mostrar_monitorizacion
    }

    pagina = st.query_params.get(
        "pagina", "inicio"
    )

    paginas.get(
        pagina, mostrar_inicio
    )()


if __name__ == "__main__":
    main()