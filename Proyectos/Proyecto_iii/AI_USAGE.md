# Uso de IA en COFI

En este proyecto la IA aparece de dos formas distintas y quiero separarlas bien:

1. **IA generativa dentro de la aplicación**: la API de NVIDIA, que forma parte del producto (sección 1).
2. **Asistentes de IA que usé mientras desarrollaba**: ChatGPT y Claude, como apoyo para programar, depurar y documentar (sección 2).

---

## 1. IA generativa integrada en la aplicación (NVIDIA)

### Herramienta

Uso la **API de NVIDIA** a través de la librería `openai`, porque NVIDIA ofrece un endpoint compatible con OpenAI (`https://integrate.api.nvidia.com/v1`). El modelo se configura con la variable `NVIDIA_MODEL`; por defecto es NVIDIA Nemotron (`nvidia/nemotron-3.5-super-vl-120b-a12b`), con temperatura 0,1 para que las respuestas sean estables.

Todo está en `starter/ia_client.py`, en la clase `AIClient`.

### Para qué la uso

La IA generativa complementa al modelo de scikit-learn (TF-IDF + regresión logística), no lo sustituye. El modelo clasifica el sentimiento de las reseñas y el buscador TF-IDF encuentra las reseñas relevantes; NVIDIA se encarga de lo que necesita entender lenguaje:

| Método | Qué hace |
|---|---|
| `ask_nvidia()` | Hace la petición, limpia el Markdown, convierte a JSON y reintenta hasta 3 veces si la respuesta se corta o no es válida |
| `analyze_review()` | Etiqueta 7 aspectos de una reseña (ruido, ambiente, bebidas, comida, precio, comodidad, atención) como `positivo`, `negativo`, `neutro` o `no_mencionado` |
| `interpret_preferences()` | Convierte una petición libre en 5 preferencias (tranquilidad, trabajar, wifi, matcha, brunch) para ampliar la búsqueda |
| `extract_preferences()` | Separa una petición en preferencias abiertas, sin categorías fijas (por ejemplo "ambiente estilo Harry Potter") |
| `expand_preferences()` | Genera de 4 a 6 términos de búsqueda en español e inglés por preferencia |
| `evaluate_candidates()` | Lee las reseñas de cada cafetería candidata y dice si cada preferencia está confirmada, parcial, mixta, desconocida o contradicha |
| `generate_recommendation_texts()` | Redacta una explicación natural de cada recomendación a partir de esa evaluación |
| `explain_recommendation()` | Explica una recomendación a partir de una reseña real |

En los prompts pido que use solo la información de las reseñas, que no invente características y que diga cuándo no hay información suficiente. Por ejemplo, en una prueba real explicó que Federal Cafe podía encajar porque una reseña hablaba de estudiar o trabajar con el ordenador, pero dejó claro que esa reseña no permitía confirmar si era un sitio tranquilo.

**Lo que no hace la IA:** no inventa cafeterías ni decide las puntuaciones. Los candidatos salen siempre de la búsqueda en reseñas reales y la puntuación final la calcula mi código (los pesos están explicados en el README, sección 6).

También uso NVIDIA de forma offline para generar `data/rankings.json` con `generar_rankings.py`, de modo que la página de rankings no llama a la IA en cada visita.

### Modo mock y modo real

| `MODO_IA` | Comportamiento |
|---|---|
| `mock` | Respuestas simuladas, sin red ni clave. Es el modo por defecto y el que usan los tests, el CI y Docker. El análisis de aspectos en mock usa reglas por palabras clave (explicado en el README, sección 7), así que la demo enseña algo con sentido aunque no haya clave |
| `real` | Llamadas reales a NVIDIA con `NVIDIA_API_KEY` |

Los dos modos tienen exactamente la misma interfaz (mismos métodos y mismo formato de salida), así que pasar de uno a otro es cambiar una variable de entorno.

### Pruebas que hice con la IA integrada

**En mock:**

- Pipeline completo con una reseña de cada una de las 760 cafeterías (`outputs/resultados_pipeline_mock.csv`).
- Con la muestra de 300 reseñas, el pipeline procesó 145 cafeterías y el recomendador devolvió tres recomendaciones.
- Instalación limpia desde GitHub en un entorno nuevo: el recomendador funcionó solo con los ficheros del repositorio y pasaron los tests (24 en el Proyecto II; ahora son 68).

**En real:**

- Interpretación de preferencias: detectó bien tranquilidad, trabajar, wifi y matcha en una petición en lenguaje natural.
- Pipeline con cinco reseñas de cinco cafeterías: las cinco peticiones devolvieron HTTP 200 y los resultados se guardaron en `outputs/resultados_pipeline_real.csv`. Después generé `outputs/resumen_opiniones.csv` con `starter.review_summary`.
- Explicaciones basadas en reseñas reales (el ejemplo de Federal Cafe de arriba).
- Recomendador libre e inteligente con NVIDIA, y generación de los 10 rankings de `rankings.json`.

**Tests automáticos:** ninguno llama a NVIDIA. Los de `AIClient` simulan las respuestas con `monkeypatch` (incluidos JSON inválidos y errores de conexión) y los de la API usan `MODO_IA=mock`.

### Seguridad

- La clave está en la variable de entorno `NVIDIA_API_KEY`, en un `.env` local que está en `.gitignore`.
- `.env.example` enseña todas las variables sin ningún valor privado.
- En Docker y Render la clave se pasa como variable de entorno del servicio (en Render, como secreto).

### Limitaciones

- La IA puede interpretar mal reseñas ambiguas o ver características que no están claras.
- Las reseñas no siempre hablan de lo que pide el usuario (puede decir que es buen sitio para estudiar pero no si hay enchufes). Por eso existe el estado `unknown` y la cobertura de evidencia.
- Aunque el prompt pide no inventar, las explicaciones son orientativas, no una garantía.
- Analizar las 103.082 reseñas con NVIDIA serían demasiadas peticiones. Por eso el procesamiento masivo lo hacen el modelo de sklearn y el TF-IDF en local, y NVIDIA se reserva para tareas concretas.
- Las opiniones son históricas y algunas cafeterías habrán cambiado.

---

## 2. Asistentes de IA usados durante el desarrollo

### Herramientas

- **ChatGPT (OpenAI)**, durante el Proyecto II y el desarrollo de COFI.
- **Claude (Anthropic)**, sobre todo en la fase final del Proyecto III.

### Para qué los usé

- **Dudas y conceptos:** explicaciones de Machine Learning (TF-IDF, métricas como el F1-macro, desequilibrio de clases), de Flask (blueprints, códigos de error) y de Streamlit (estado de sesión, parámetros de la URL).
- **Estructura del proyecto:** ideas para organizar el código en módulos (`starter/`, `app/routers/`, `web/`) y separar la lógica del modelo de la interfaz.
- **Implementación y revisión de código Python**, y **depuración** de errores (por ejemplo imports rotos y rutas al `.env` que dependían de dónde estuviera la carpeta).
- **Dashboard y CSS:** estructura de las páginas de Streamlit y ayuda con los estilos de `static/`.
- **Tests:** ideas de casos con pytest y cómo simular la API de NVIDIA con `monkeypatch`.
- **CI, Docker y despliegue:** el workflow de GitHub Actions (`.github/workflows/ci.yml`), el `Dockerfile`, el `docker-compose.yml`, el `render.yaml` y entender por qué Render se quedaba sin memoria.
- **Monitorización:** el endpoint `/metrics` y la página de Estado con métricas y logs recientes.
- **Últimos cambios antes de entregar:** mover el catálogo y las fichas a la API (`/cafes`), juntar en `starter/rutas.py` la elección del dataset para poder subirlo comprimido, el análisis por palabras clave del modo mock, sacar las capturas de `docs/capturas/` con un navegador automático y medir la memoria de la API. También me ayudó a darme cuenta de que `cofi.db` tenía mi correo y el hash de mi contraseña, y la dejé con un usuario de demo.
- **Documentación:** apoyo en la redacción y revisión del README y de este fichero.
- **Revisión final:** repasar el proyecto contra el guion del profesor para ver qué faltaba (por ejemplo no tenía CI ni empaquetado con Docker).

Además, la imagen de portada de las fichas de cafetería es una ilustración generada con IA, no una foto real del local (lo indico en `web/cafeterias/ficha.py`).

### Qué hice yo

- Elegir el problema, el dataset y el enfoque (recomendar a partir de reseñas reales y no solo de la nota media).
- La limpieza de datos del Proyecto I y la selección de cafeterías.
- El diseño del recomendador: los modos, las expresiones regulares de los perfiles, las fórmulas de puntuación y sus pesos, el filtro de reseñas positivas y el motor inteligente con estados de evidencia.
- Los prompts de NVIDIA y el formato JSON de cada respuesta.
- El diseño de la web: páginas, textos, estilo visual y los extras (rankings, Club COFI con puntos y niveles, blog, COFI Match).
- Las pruebas en modo real con NVIDIA y las decisiones sobre qué dejar fuera.

### Cómo verifiqué lo que me daba la IA

No di nada por bueno sin probarlo:

- **Ejecutando el código** cada vez: entrenamiento (`python -m starter.train`, comprobando que las métricas salían iguales), pipeline, recomendador por terminal, API con `curl` y la web contra la API encendida.
- **Pasando los tests** con `python -m pytest` después de cada cambio (último resultado: 68 passed) y desde un clon limpio del repositorio. Cuando cambié el mock, un test antiguo del pipeline dejó de pasar porque esperaba `no_mencionado` en todo; lo revisé y actualicé el test a lo que tiene que salir ahora, en vez de tocar el código para que pasara.
- **Comparando resultados con los datos:** mirando que las cafeterías recomendadas tuvieran de verdad reseñas que hablaran de lo pedido, y que las explicaciones de NVIDIA se correspondieran con la reseña usada.
- **Revisando y adaptando** las propuestas a mi código y a mi estilo. Cuando algo no lo entendía, lo preguntaba hasta entenderlo o no lo usaba.
- Con los ficheros de CI y Docker comprobé que la sintaxis fuera válida (`docker compose config`) y ejecuté en local los mismos pasos que hace el workflow (ruff, importar `api` y `dashboard`, pytest con `MODO_IA=mock`).
- **Mirando el resultado en la web**, no solo en la terminal: por ejemplo, la primera versión de la ficha por la API sacaba de ejemplo reseñas en italiano, y la cambié para que salgan primero las que están en español. Y al pasar el catálogo a la API vi que se estaba cargando el dataset dos veces; lo arreglé para que reutilice el del recomendador.
- **Comprobando la memoria** del proceso de la API (`/proc/<pid>/status`) para entender el problema de Render con números en vez de suponerlo.
- **Optimizar la memoria para el despliegue:** Claude me ayudó a que la API cupiera en los 512 MB de Render Free (cargar solo las columnas necesarias, buscador sin copias y sentimiento solo en las candidatas, `MALLOC_ARENA_MAX=2`). Lo verifiqué midiendo el `VmRSS`/`VmHWM` del worker de gunicorn en Docker antes y después (pico de 640 a 390 MB) y comparando el top-5 de cuatro búsquedas en modo libre antes y después del cambio, que salió idéntico.

---

## 3. Referencias

- Pérez-Núñez, P., Blanco, E., Bolón-Canedo, V. y Remeseiro, B. *TripAdvisor Restaurant Reviews* (v2.0.0). Zenodo. <https://doi.org/10.5281/zenodo.14622324>. Licencia CC BY 4.0.
- NVIDIA API (endpoint compatible con OpenAI), modelo NVIDIA Nemotron: <https://build.nvidia.com>
- OpenAI Python SDK (`openai`), usado como cliente de NVIDIA: <https://github.com/openai/openai-python>
- OpenAI. *ChatGPT*, asistente usado durante el desarrollo: <https://chatgpt.com>
- Anthropic. *Claude*, asistente usado durante el desarrollo: <https://claude.ai>
- Geoapify Geocoding API: <https://www.geoapify.com> y Nominatim (OpenStreetMap): <https://nominatim.org>
- Documentación de scikit-learn, Flask, Streamlit, pandas, pytest, GitHub Actions, Docker y Render consultada durante el desarrollo.
