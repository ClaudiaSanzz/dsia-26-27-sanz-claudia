"""Monitorización del sistema COFI (línea de Operación)."""

import pandas as pd
import streamlit as st

from web.cliente_api import ClienteAPI


def mostrar_salud(cliente):
    """Muestra el resultado de /health."""

    resultado, error = cliente.comprobar_estado()

    if error:
        st.error(error)
        return False

    if resultado is None:
        st.warning("No hay información del servicio.")
        return False

    # Estado general
    estado = resultado.get("status", "unknown")

    if estado == "ok":
        st.success("Todos los servicios están disponibles.")
    else:
        st.warning(
            "El sistema presenta alguna incidencia."
        )

    # Comprobaciones individuales
    st.subheader("Comprobaciones (/health)")

    comprobaciones = resultado.get("checks", {})

    nombres = {
        "api": "API Flask",
        "data": "Dataset de cafeterías",
        "model": "Modelo de sentimiento",
        "vectorizer": "Vectorizador"
    }

    for clave, disponible in comprobaciones.items():

        nombre = nombres.get(clave, clave)

        if disponible:
            st.write(f"✅ {nombre}: disponible")
        else:
            st.write(f"❌ {nombre}: no disponible")

    # Respuesta completa para supervisión
    with st.expander("Ver respuesta de /health"):
        st.json(resultado)

    return True


def mostrar_metricas(cliente):
    """Muestra métricas, estado del modelo y logs (/metrics)."""

    metricas, error = cliente.obtener_metricas()

    if error:
        st.warning(f"No se pudieron obtener las métricas: {error}")
        return

    peticiones = metricas.get("requests", {})
    modelo = metricas.get("model", {})
    datos = metricas.get("data", {})

    st.subheader("Métricas básicas (/metrics)")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Peticiones",
        peticiones.get("total_requests", 0)
    )
    col2.metric(
        "Errores 5xx",
        peticiones.get("errors_5xx", 0)
    )
    col3.metric(
        "Activa desde hace",
        f"{peticiones.get('uptime_s', 0) / 60:.1f} min"
    )
    col4.metric(
        "Modo IA",
        metricas.get("ai_mode", "-")
    )

    endpoints = peticiones.get("endpoints", {})

    if endpoints:
        tabla = pd.DataFrame([
            {
                "Endpoint": nombre,
                "Peticiones": info["requests"],
                "Latencia media (ms)": info["avg_latency_ms"]
            }
            for nombre, info in endpoints.items()
        ]).sort_values("Peticiones", ascending=False)

        st.dataframe(tabla, hide_index=True, width="stretch")
    else:
        st.caption("Todavía no se ha registrado ninguna petición.")

    st.subheader("Modelo y datos")

    col_modelo, col_datos = st.columns(2)

    with col_modelo:
        st.write(f"**Modelo:** {modelo.get('type', '-')}")

        fichero = modelo.get("model_file", {})
        if fichero.get("exists"):
            st.write(
                f"**model.joblib:** {fichero.get('size_kb')} KB · "
                f"modificado {fichero.get('modified')}"
            )

        st.write(
            "**Cargado en memoria:** "
            + ("sí" if modelo.get("loaded") else "todavía no (carga bajo demanda)")
        )

        if modelo.get("classes"):
            st.write(f"**Clases:** {', '.join(modelo['classes'])}")
            st.write(f"**Vocabulario TF-IDF:** {modelo.get('vocabulary_size')}")

    with col_datos:
        st.write(f"**Dataset:** `{datos.get('dataset', '-')}`")

        if datos.get("loaded"):
            st.write(f"**Reseñas cargadas:** {datos.get('reviews')}")
            st.write(f"**Cafeterías:** {datos.get('cafes')}")
        else:
            st.write("**Recomendador:** sin cargar (se carga en la primera recomendación)")

        rankings = datos.get("rankings_file", {})
        if rankings.get("exists"):
            st.write(f"**rankings.json:** actualizado {rankings.get('modified')}")

    st.subheader("Logs recientes de la API")

    logs = metricas.get("logs", [])

    if logs:
        st.dataframe(
            pd.DataFrame(list(reversed(logs))),
            hide_index=True,
            width="stretch"
        )
    else:
        st.caption("No hay logs todavía.")

    with st.expander("Ver respuesta de /metrics"):
        st.json(metricas)


def mostrar_monitorizacion():
    """Comprueba el estado de nuestra API Flask."""

    st.title("Estado del sistema")

    cliente = ClienteAPI()

    st.write(
        "Consulta el funcionamiento de los servicios "
        "que utiliza COFI. Los datos vienen en directo de la API "
        f"configurada en `API_URL` ({cliente.url})."
    )

    if st.button("Actualizar estado"):
        st.rerun()

    if mostrar_salud(cliente):
        mostrar_metricas(cliente)
