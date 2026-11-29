
"""COFI Match: asistente de recomendación personalizada."""

import os
import base64
import html

from pathlib import Path

import requests
import streamlit as st


API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


PLANES = {
    "focus": {
        "titulo": "Tu pequeño refugio de concentración",
        "subtitulo": (
            "Encuentra ese rincón en el que las horas "
            "pasan sin darte cuenta."
        ),
        "pregunta": "¿Qué tienes entre manos hoy?",
        "actividades": [
            "Una jornada de trabajo con el portátil",
            "Una tarde intensa de estudio",
            "Un libro y un rato para mí",
            "Un proyecto creativo"
        ],
        "pregunta_prioridades": (
            "¿Qué no puede faltar en tu rincón ideal?"
        ),
        "prioridades": [
            "Silencio y tranquilidad",
            "Conexión Wi-Fi",
            "Enchufes disponibles",
            "Mesas amplias",
            "Asientos cómodos",
            "Luz natural",
            "Café de especialidad",
            "Precios asequibles"
        ],
        "placeholder": (
            "Me encantan los sitios con estanterías de libros, "
            "música suave y luces cálidas..."
        )
    },

    "social": {
        "titulo": "Los mejores planes empiezan con un café",
        "subtitulo": (
            "Un lugar bonito para compartir algo más que una taza."
        ),
        "pregunta": "¿Qué momento quieres compartir?",
        "actividades": [
            "Una tarde de confidencias con amigas",
            "Una primera cita",
            "Un encuentro con un grupo de amigos",
            "Un plan especial en pareja",
            "Una celebración"
        ],
        "pregunta_prioridades": "¿Qué ambiente te apetece?",
        "prioridades": [
            "Ambiente íntimo y romántico",
            "Ambiente animado y divertido",
            "Tranquilidad para conversar",
            "Terraza al aire libre",
            "Decoración con encanto",
            "Comida para compartir",
            "Cócteles y bebidas originales",
            "Espacio para grupos"
        ],
        "placeholder": (
            "Algo romántico, con velas y decoración "
            "que me recuerde a París..."
        )
    },

    "trendy": {
        "titulo": "Hoy toca darse un capricho",
        "subtitulo": (
            "Cosas ricas, lugares bonitos y disfrutar "
            "sin mirar el reloj."
        ),
        "pregunta": "¿Qué te pide el cuerpo?",
        "actividades": [
            "Un brunch de película",
            "Un buen café de especialidad",
            "Un matcha y algo dulce",
            "Un desayuno sin prisas",
            "Descubrir repostería diferente"
        ],
        "pregunta_prioridades": "¿Qué haría perfecto tu plan?",
        "prioridades": [
            "Tortitas y tostadas",
            "Tartas caseras",
            "Repostería artesanal",
            "Opciones veganas",
            "Opciones sin gluten",
            "Decoración aesthetic",
            "Terraza al aire libre",
            "Bebidas originales",
            "Ingredientes de calidad"
        ],
        "placeholder": (
            "Estoy buscando una tarta de pistacho espectacular, "
            "un buen matcha y una decoración bonita..."
        )
    },

    "surprise": {
        "titulo": "Los mejores sitios son los inesperados",
        "subtitulo": (
            "Sal de la rutina y descubre otra cara de Madrid."
        ),
        "pregunta": "¿A dónde te gustaría transportarte?",
        "actividades": [
            "A otra época",
            "A un lugar de película",
            "A un rincón secreto de Madrid",
            "A otro país",
            "Sorpréndeme de verdad"
        ],
        "pregunta_prioridades": (
            "¿Qué tipo de lugar te conquistaría?"
        ),
        "prioridades": [
            "Decoración vintage",
            "Ambiente mágico y literario",
            "Cafeterías temáticas",
            "Lugares escondidos",
            "Arquitectura singular",
            "Sabores diferentes",
            "Ambiente artístico",
            "Historia y tradición",
            "Estética original"
        ],
        "placeholder": (
            "Un sitio que parezca sacado de Harry Potter, "
            "de Gilmore Girls o de una película de los años 90..."
        )
    }
}


CODIGOS = {
    "focus": {
        "Silencio y tranquilidad": "quiet",
        "Mesas amplias": "work"
    },
    "social": {
        "Tranquilidad para conversar": "chat",
        "Espacio para grupos": "friends"
    },
    "trendy": {
        "Bebidas originales": "coffee",
        "Tortitas y tostadas": "brunch"
    },
    "surprise": {
        "Lugares escondidos": "hidden",
        "Estética original": "original"
    }
}
ICONOS_ACTIVIDADES = {
    "focus": ["💻", "📚", "📖", "✏️"],

    "social": ["☕", "🤍", "👥", "🌷", "🥂"],

    "trendy": ["🥞", "☕", "🍵", "🥐", "🍰"],

    "surprise": ["🕰️", "🎬", "🗝️", "🌍", "✨"]
}
def obtener_codigos(modo, actividad, prioridades):
    """Traduce las opciones visuales al recomendador."""

    traducciones = CODIGOS.get(modo, {})

    codigos = [
        traducciones[p]
        for p in prioridades
        if p in traducciones
    ]

    # La actividad también ayuda a definir el modo.
    actividad = actividad.lower()

    if modo == "focus":
        if "trabajar" in actividad or "estudiar" in actividad:
            codigos.append("work")

    elif modo == "social":
        if "grupo" in actividad:
            codigos.append("friends")

    elif modo == "trendy":
        if "brunch" in actividad:
            codigos.append("brunch")
        elif "matcha" in actividad:
            codigos.append("coffee")

    elif modo == "surprise":
        if "escondido" in actividad:
            codigos.append("hidden")
        elif "original" in actividad:
            codigos.append("original")

    # Eliminamos duplicados sin cambiar el orden.
    return list(dict.fromkeys(codigos))


def crear_busqueda(modo, actividad, prioridades, detalle):
    """Construye la petición personalizada del usuario."""

    partes = []

    if actividad:
        partes.append(
            f"El plan que me apetece es: {actividad}."
        )

    if prioridades:
        partes.append(
            f"Me gustaría encontrar: {', '.join(prioridades)}."
        )

    if detalle.strip():
        partes.append(
            f"Otros detalles importantes para mí: {detalle.strip()}."
        )

    return " ".join(partes)

def consultar_recomendador(modo, codigos, texto):
    """Consulta el ranking híbrido de nuestra API."""

    try:
        respuesta = requests.post(
            f"{API_URL}/recommend",
            json={
                "mode": modo,
                "preferences": codigos,
                "text": texto
            },
            timeout=120
        )

        if not respuesta.ok:
            try:
                error = respuesta.json().get("error")
            except ValueError:
                error = None

            return None, (
                f"Error de la API ({respuesta.status_code}): "
                f"{error or 'No se pudo completar la búsqueda.'}"
            )

        return respuesta.json(), None

    except requests.RequestException:
        return None, (
            "No podemos conectar con COFI. "
            "Comprueba que Flask está funcionando."
        )



def cargar_fondo_match():
    """Carga la imagen decorativa del cuestionario."""

    raiz = Path(__file__).resolve().parents[2]

    ruta = (
        raiz / "static" / "cafeterias" / "fondo_match.jpg"
    )

    if not ruta.is_file():
        return

    imagen = base64.b64encode(
        ruta.read_bytes()
    ).decode("ascii")

    st.html(f"""
    <style>
    .st-key-cofi_match {{
        background-image:
            linear-gradient(
                90deg,
                rgba(255, 249, 240, 0.96) 0%,
                rgba(255, 249, 240, 0.88) 65%,
                rgba(255, 249, 240, 0.18) 100%
            ),
            url('data:image/jpeg;base64,{imagen}');
    }}
    </style>
    """)


def mostrar_progreso(paso):
    """Muestra los tres pasos del cuestionario."""

    nombres = ["Tu plan", "Preferencias", "Detalles"]

    contenido = '<div class="match-progreso">'

    for numero, nombre in enumerate(nombres, start=1):

        clase = ""

        if numero < paso:
            clase = "completado"

        elif numero == paso:
            clase = "activo"

        simbolo = "✓" if numero < paso else str(numero)

        contenido += f"""
        <div class="match-paso">

            <div class="match-numero {clase}">
                {simbolo}
            </div>

            <small>{nombre}</small>

        </div>
        """

        if numero < 3:

            linea = "completado" if numero < paso else ""

            contenido += f"""
            <div class="match-linea {linea}"></div>
            """

    contenido += "</div>"

    st.html(contenido)


def mostrar_actividades(modo, plan):
    """Primer paso: tarjetas de selección de actividad."""

    st.subheader(plan["pregunta"])

    st.html("""
    <p class="match-ayuda">
        Elige el plan que más te apetezca hoy.
    </p>
    """)

    clave = f"actividad_guardada_{modo}"

    actividad = st.session_state.get(clave)

    iconos = ICONOS_ACTIVIDADES.get(modo, [])

    with st.container(key="match_actividades"):

        columnas = st.columns(2, gap="medium")

        for indice, opcion in enumerate(plan["actividades"]):

            icono = (
                iconos[indice]
                if indice < len(iconos)
                else "☕"
            )

            seleccionada = actividad == opcion

            tipo = "primary" if seleccionada else "secondary"

            with columnas[indice % 2]:

                if st.button(
                    f"{icono}  {opcion}",
                    key=f"actividad_{modo}_{indice}",
                    type=tipo,
                    use_container_width=True
                ):

                    st.session_state[clave] = opcion

                    st.rerun()

    with st.container(key="match_navegacion"):

        izquierda, centro, derecha = st.columns([1, 2, 1])

        with centro:

            if st.button(
                "Continuar →",
                key="match_siguiente_1",
                type="primary",
                disabled=not actividad,
                use_container_width=True
            ):

                st.session_state["match_paso"] = 2

                st.rerun()


def mostrar_prioridades(modo, plan):
    """Segundo paso: preferencias del usuario."""

    st.subheader(plan["pregunta_prioridades"])

    st.html("""
    <p class="match-ayuda">
        Los pequeños detalles hacen especial cada plan.
        Puedes elegir tantas opciones como quieras.
    </p>
    """)

    clave = f"match_prioridades_{modo}"

    seleccionadas = st.session_state.get(clave, [])

    with st.container(key="match_opciones"):

        columnas = st.columns(2, gap="medium")

        for indice, prioridad in enumerate(
            plan["prioridades"]
        ):

            seleccionada = prioridad in seleccionadas

            tipo = "primary" if seleccionada else "secondary"

            etiqueta = (
                f"✓  {prioridad}"
                if seleccionada
                else prioridad
            )

            with columnas[indice % 2]:

                if st.button(
                    etiqueta,
                    key=f"prioridad_{modo}_{indice}",
                    type=tipo,
                    use_container_width=True
                ):

                    nuevas = seleccionadas.copy()

                    if prioridad in nuevas:
                        nuevas.remove(prioridad)
                    else:
                        nuevas.append(prioridad)

                    st.session_state[clave] = nuevas

                    st.rerun()

    with st.container(key="match_navegacion"):

        izquierda, derecha = st.columns(2)

        with izquierda:

            if st.button(
                "← Anterior",
                key="match_anterior_2",
                use_container_width=True
            ):

                st.session_state["match_paso"] = 1

                st.rerun()

        with derecha:

            if st.button(
                "Continuar →",
                key="match_siguiente_2",
                type="primary",
                use_container_width=True
            ):

                st.session_state["match_paso"] = 3

                st.rerun()


def mostrar_detalles(modo, plan):
    """Tercer paso: detalles libres y búsqueda."""

    st.subheader("Ponle tu toque personal")

    st.html("""
    <p class="match-ayuda">
        ¿Algún capricho, una estética favorita o un lugar
        que siempre has soñado encontrar?
        Cuéntanoslo con tus propias palabras.
    </p>
    """)

    detalle = st.text_area(
        "Describe tu cafetería ideal",
        value=st.session_state.get(
            f"detalle_guardado_{modo}", ""
        ),
        placeholder=plan["placeholder"],
        key=f"match_detalle_{modo}",
        label_visibility="collapsed",
        height=150
    )

    st.session_state[
        f"detalle_guardado_{modo}"
    ] = detalle

    actividad = st.session_state.get(
        f"actividad_guardada_{modo}",
        plan["actividades"][0]
    )

    prioridades = st.session_state.get(
        f"match_prioridades_{modo}", []
    )

    # Resumen de lo que ha elegido el usuario

    actividad_segura = html.escape(actividad)

    resumen_prioridades = html.escape(
        ", ".join(prioridades)
    )

    detalle_seguro = html.escape(detalle.strip())

    resumen = f"""
    <div class="match-resumen">

        <h4>☕ Así sería tu plan ideal</h4>

        <p>
            <strong>Tu plan:</strong>
            {actividad_segura}
        </p>
    """

    if prioridades:

        resumen += f"""
        <p>
            <strong>Lo que te apetece:</strong>
            {resumen_prioridades}
        </p>
        """

    if detalle.strip():

        resumen += f"""
        <p>
            <strong>Tu toque personal:</strong>
            {detalle_seguro}
        </p>
        """

    resumen += "</div>"

    st.html(resumen)

    with st.container(key="match_navegacion"):

        izquierda, derecha = st.columns([1, 2])

        with izquierda:

            if st.button(
                "← Anterior",
                key="match_anterior_3",
                use_container_width=True
            ):

                st.session_state["match_paso"] = 2

                st.rerun()

        with derecha:

            buscar = st.button(
                "✦ Encontrar mi rincón ideal",
                key="match_encontrar",
                type="primary",
                use_container_width=True
            )

    if buscar:

        codigos = obtener_codigos(
            modo, actividad, prioridades
        )

        texto = crear_busqueda(
            modo, actividad, prioridades, detalle
        )

        with st.spinner(
            "Estamos buscando esos pequeños rincones "
            "que podrían conquistarte..."
        ):

            resultado, error = consultar_recomendador(
                modo, codigos, texto
            )

        if error:

            st.error(error)

        elif resultado is not None:

            st.session_state["cofi_resultados"] = resultado

            st.session_state["cofi_modo_resultados"] = modo

            st.success(
                "¡Hemos encontrado algunos rincones para ti!"
            )


def mostrar_match(modo):
    """Muestra el cuestionario personalizado de COFI."""

    if modo not in PLANES:
        return

    plan = PLANES[modo]

    if st.session_state.get("match_modo") != modo:

        st.session_state["match_modo"] = modo
        st.session_state["match_paso"] = 1

        # No mostramos resultados de un plan anterior
        st.session_state.pop("cofi_resultados", None)
        st.session_state.pop("cofi_modo_resultados", None)

    paso = st.session_state.get("match_paso", 1)

    cargar_fondo_match()

    with st.container(key="cofi_match"):

        mostrar_progreso(paso)

        st.html(f"""
        <div class="match-encabezado">

            <span>✦ COFI MATCH</span>

            <h2>{plan["titulo"]}</h2>

            <p>{plan["subtitulo"]}</p>

        </div>

        <div class="match-separador">☕</div>
        """)

        if paso == 1:

            mostrar_actividades(modo, plan)

        elif paso == 2:

            mostrar_prioridades(modo, plan)

        else:

            mostrar_detalles(modo, plan)
