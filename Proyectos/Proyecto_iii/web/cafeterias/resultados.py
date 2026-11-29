"""Resultados de las recomendaciones de COFI."""

import streamlit as st
import html


def mostrar_resultados():
    """Muestra las recomendaciones devueltas por Flask."""

    resultado = st.session_state.get("cofi_resultados")

    if resultado is None:
        return

    modo_actual = st.query_params.get("modo", "focus")
    modo_guardado = st.session_state.get("cofi_modo_resultados")

    if modo_guardado != modo_actual:
        return

    cafeterias = resultado.get("recommendations", [])

    if not cafeterias:
        st.warning(
            "Esta vez no hemos encontrado tu rincón ideal. "
            "¿Probamos con un plan un poquito diferente?"
        )
        return

    # Estilos de las recomendaciones
    st.html("""
    <style>

    .cofi-recomendacion {
        color: #94785F;
        font-size: 11px;
        letter-spacing: 2px;
        font-weight: 600;
        margin-bottom: 12px;
    }

    .cofi-afinidad {
        color: #65764E;
        font-size: 14px;
        font-weight: 600;
        margin-top: 15px;
        margin-bottom: 8px;
    }

    .cofi-barra-fondo {
        background-color: #E8DED0;
        height: 7px;
        border-radius: 20px;
        overflow: hidden;
        margin-bottom: 22px;
    }

    .cofi-barra-progreso {
        background-color: #7D9069;
        height: 100%;
        border-radius: 20px;
    }

    .cofi-explicacion {
        background-color: #F7F1E8;
        border-left: 3px solid #B49A7D;
        border-radius: 0 12px 12px 0;
        padding: 18px;
        margin-top: 12px;
        margin-bottom: 18px;
        color: #604B3B;
        font-size: 15px;
        line-height: 1.8;
    }

    .cofi-explicacion-titulo {
        color: #65472F;
        font-size: 16px;
        font-weight: 600;
        margin-bottom: 8px;
    }

    </style>
    """)

    # Encabezado de los resultados
    st.html("""
    <div class="explorar-resultados-titulo">
        <h2>Rincones que podrían conquistarte</h2>
        <p>
            Cada plan tiene su lugar.
            Hemos seleccionado algunos especialmente para ti.
        </p>
    </div>
    """)

    columnas = st.columns(2, gap="medium")

    for posicion, cafe in enumerate(cafeterias, start=1):

        item_id = str(cafe.get("itemId", ""))
        nombre = cafe.get("name", "Cafetería")
        valoracion = cafe.get("valoracion_media")
        num_resenas = cafe.get("num_resenas")
        explicacion = cafe.get("explanation")
        compatibilidad = cafe.get("compatibility")

        with columnas[(posicion - 1) % 2]:

            with st.container(border=True):

                # Número de recomendación
                st.html(f"""
                <div class="cofi-recomendacion">
                    TU PRÓXIMO RINCÓN · {posicion:02d}
                </div>
                """)

                st.subheader(nombre)

                # Valoración y opiniones
                izquierda, derecha = st.columns(2)

                with izquierda:
                    if isinstance(valoracion, (int, float)):
                        st.write(f"★ **{valoracion:.1f}/5**")
                    else:
                        st.caption("Sin valoración")

                with derecha:
                    if num_resenas is not None:
                        st.write(f"{num_resenas} opiniones")

                # Afinidad con las preferencias del usuario
                if isinstance(compatibilidad, (int, float)):

                    porcentaje = min(
                        100, max(0, compatibilidad)
                    )

                    st.html(f"""
                    <div class="cofi-afinidad">
                        {porcentaje:.0f}% de afinidad contigo
                    </div>

                    <div class="cofi-barra-fondo">
                        <div
                            class="cofi-barra-progreso"
                            style="width: {porcentaje}%;">
                        </div>
                    </div>
                    """)

                # Recomendación personalizada
                if explicacion:

                    texto_seguro = html.escape(
                        str(explicacion)
                    )

                    st.html(f"""
                    <div class="cofi-explicacion">

                        <div class="cofi-explicacion-titulo">
                            Por qué creemos que te gustará
                        </div>

                        {texto_seguro}

                    </div>
                    """)

                else:
                    st.caption(
                        "Un nuevo rincón de Madrid "
                        "que merece la pena descubrir."
                    )

                # Acceso a la ficha de la cafetería
                if item_id:

                    if st.button(
                        "Descubrir este rincón →",
                        key=f"resultado_ficha_{posicion}_{item_id}",
                        use_container_width=True,
                        type="primary"
                    ):

                        st.query_params["pagina"] = "ficha"
                        st.query_params["id"] = item_id

                        if "modo" in st.query_params:
                            del st.query_params["modo"]

                        st.rerun()