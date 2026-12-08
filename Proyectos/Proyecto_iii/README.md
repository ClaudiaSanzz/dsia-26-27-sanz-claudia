# COFI: recomendador de cafeterías de Madrid

Proyecto III (Desarrollo End-to-End) del Máster en Inteligencia Artificial Aplicada (ICAI, Universidad Pontificia Comillas).

COFI es un sistema de recomendación de cafeterías de Madrid. Le dices qué plan tienes (estudiar, quedar con amigos, tomar un brunch, descubrir algo diferente) o lo escribes con tus palabras, y te devuelve las cafeterías que mejor encajan, con una explicación basada en reseñas reales. Detrás hay un modelo de scikit-learn, un buscador de reseñas con TF-IDF, IA generativa (NVIDIA) para interpretar peticiones y explicar resultados, una API en Flask y una web en Streamlit que consume esa API.

**URL de despliegue:** <https://cofi-web.onrender.com>

Índice:

1. [De dónde viene: continuidad con el Proyecto II](#1-de-dónde-viene-continuidad-con-el-proyecto-ii)
2. [Qué cumple del guion](#2-qué-cumple-del-guion)
3. [Arquitectura y estructura de carpetas](#3-arquitectura-y-estructura-de-carpetas)
4. [El pipeline paso a paso](#4-el-pipeline-paso-a-paso)
5. [El modelo de scikit-learn](#5-el-modelo-de-scikit-learn)
6. [Cómo funciona el recomendador](#6-cómo-funciona-el-recomendador)
7. [IA generativa (NVIDIA) y modo mock](#7-ia-generativa-nvidia-y-modo-mock)
8. [Los extras que añadí](#8-los-extras-que-añadí)
9. [La API](#9-la-api)
10. [El dashboard / web](#10-el-dashboard--web)
11. [Instalación y uso](#11-instalación-y-uso)
12. [Tests y CI](#12-tests-y-ci)
13. [Docker](#13-docker)
14. [Despliegue en Render](#14-despliegue-en-render)
15. [Capturas: evidencia de que la web usa la API](#15-capturas-evidencia-de-que-la-web-usa-la-api)
16. [Guion de la demo (5-7 minutos)](#16-guion-de-la-demo-5-7-minutos)
17. [Limitaciones y posibles mejoras](#17-limitaciones-y-posibles-mejoras)
18. [Datos y licencia](#18-datos-y-licencia)

---

## 1. De dónde viene: continuidad con el Proyecto II

En el Proyecto II hice **Café Match**, que funcionaba solo por terminal. Tenía:

- un clasificador de sentimiento de reseñas (TF-IDF + regresión logística),
- perfiles de cafeterías sacados de las reseñas con expresiones regulares,
- un recomendador por modos (focus, social, trendy, surprise) y un modo libre,
- un buscador de reseñas por similitud coseno,
- y la integración con NVIDIA (con modo mock) para analizar reseñas, interpretar preferencias y explicar recomendaciones.

Para el Proyecto III he reutilizado todo eso tal cual (está en `starter/`, con los mismos nombres de clases) y lo he convertido en un producto completo: le he puesto una **API Flask** delante, una **web en Streamlit** que la consume, monitorización, tests de la API, CI y empaquetado con Docker. Le cambié el nombre a **COFI** porque ya no era solo "match", sino una pequeña plataforma.

Además añadí varias cosas que no pedía el guion pero que me apetecía tener para que la demo se pareciera a una app real:

| Extra | Qué es | Por qué lo añadí |
|---|---|---|
| Motor de recomendación "inteligente" | Con NVIDIA real, la IA extrae preferencias abiertas, genera sinónimos, evalúa evidencias por cafetería y redacta la explicación | Los 4 modos se quedaban cortos para peticiones como "que me recuerde a Harry Potter" |
| COFI Match | Asistente por pasos (plan, actividad, prioridades, detalles) que combina modo + texto + presupuesto | Que el usuario no tenga que saber escribir una buena consulta |
| Rankings | 10 rankings temáticos (estudiar, brunch, matcha, románticas...) generados offline con IA | Tener contenido que se cargue al instante sin llamar a la IA en cada visita |
| Club COFI | Registro, login, reseñas propias, puntos y niveles, guardado en SQLite | Que los usuarios aporten reseñas nuevas que luego se puedan añadir al dataset |
| Tu opinión | Analizar una reseña escrita por el usuario (sentimiento con sklearn + aspectos con IA) | Enseñar el modelo de forma directa en la demo |
| Catálogo y fichas | Listado de las 760 cafeterías y una ficha por cafetería con estadísticas y reseñas, servidos por la API (`/cafes`) | Explorar los datos |
| Blog, etapas, participación | Contenido estático de la portada | Darle aspecto de producto |
| Ubicaciones | Scripts que geocodifican cafeterías con Nominatim y Geoapify | Para poner un mapa más adelante (todavía no se usa en la web) |
| Estado | Página de monitorización con `/health`, métricas y logs | Requisito de operación del guion |

---

## 2. Qué cumple del guion

| Requisito | Dónde está |
|---|---|
| Pipeline E2E: ingesta, procesamiento, modelo/IA, API, dashboard, despliegue | Secciones 4 a 10 y 14 |
| Arquitectura modular y README | `starter/` (lógica), `app/routers/` (API), `web/` (interfaz), este README |
| Procesamiento de datos real | `starter/loader.py`, `validator.py`, `data_preparation.py`, `profiles.py` sobre 103.082 reseñas reales |
| Modelo sklearn + IA generativa con mock | `starter/train.py`, `predict.py`, `ia_client.py` (`MODO_IA=mock/real`) |
| Tests y CI | `tests/` (68 tests con pytest) y `.github/workflows/ci.yml` |
| Dashboard (producto y operación) | `dashboard.py` + `web/`; la página **Estado** muestra `/health`, `/metrics` y logs |
| Evidencia de que el dashboard consume el backend real | Todas las páginas con datos llaman a la API; capturas y explicación en la sección 15 |
| Despliegue o empaquetado verificable | Render en plan Free (sección 14, <https://cofi-web.onrender.com>) + `Dockerfile`, `docker-compose.yml` y `render.yaml` |
| Política de uso de IA | `AI_USAGE.md` |

---

## 3. Arquitectura y estructura de carpetas

```
            ┌────────────────────────┐        HTTP (requests)        ┌───────────────────────────┐
 usuario ──►│  Streamlit (dashboard) │ ────────────────────────────► │  API Flask (api.py)       │
            │  dashboard.py + web/   │ ◄──────────── JSON ────────── │  app/routers + starter/   │
            └────────────────────────┘          API_URL              └─────────────┬─────────────┘
                                                                                   │
                     ┌──────────────────────────────┬──────────────────────────────┼─────────────────────┐
                     ▼                              ▼                              ▼                     ▼
            models/*.joblib                data/cafeterias_*.csv            data/rankings.json      data/cofi.db
            (TF-IDF + LogReg)              (reseñas TripAdvisor)            (rankings offline)      (Club COFI)
                                                                                   ▲
                                                               NVIDIA (openai SDK) │ solo si MODO_IA=real
```

```
Proyecto_iii/
├── api.py                     # Crea la app Flask y registra todos los routers
├── dashboard.py               # Punto de entrada de Streamlit (enrutado por ?pagina=)
├── generar_rankings.py        # Genera data/rankings.json con NVIDIA real (offline)
├── actualizar_resenas.py      # Añade las reseñas del Club COFI al dataset
├── app/routers/
│   ├── health.py              # GET /health
│   ├── analyze.py             # POST /analyze
│   ├── recommend.py           # POST /recommend
│   ├── cafes.py               # GET /cafes y GET /cafes/<id> (catálogo y fichas)
│   └── metrics.py             # GET /metrics (contadores, latencias, logs en memoria)
├── starter/                   # Lógica de datos, modelo e IA (heredada del Proyecto II y ampliada)
│   ├── rutas.py               # Decide qué dataset usar (.csv, .csv.gz o muestra)
│   ├── loader.py              # CafeLoader: lee CSV (también comprimido)
│   ├── validator.py           # CafeValidator: columnas obligatorias y reseñas vacías
│   ├── data_preparation.py    # DataPreparation: deduplicado y etiquetas de sentimiento
│   ├── train.py               # SentimentTrainer: entrena y evalúa TF-IDF + LogisticRegression
│   ├── predict.py             # SentimentPredictor: carga los .joblib y predice
│   ├── profiles.py            # CafeProfiles: perfil de cada cafetería a partir de sus reseñas
│   ├── review_search.py       # ReviewSearch: búsqueda de reseñas por similitud coseno
│   ├── recommender.py         # CafeRecommender: modos y modo libre (también CLI)
│   ├── recommendation_service.py  # Servicio que usa la API: carga datos 1 vez y orquesta todo
│   ├── analysis_service.py    # Servicio de /analyze (sklearn + IA)
│   ├── catalog_service.py     # Catálogo y fichas de cafeterías (para /cafes)
│   ├── ia_client.py           # AIClient: NVIDIA real o mock
│   ├── ranking_service.py     # Categorías de rankings y generación/carga de rankings.json
│   ├── ranking_routes.py      # GET /rankings y /rankings/<categoria>
│   ├── community_service.py   # Club COFI en SQLite (usuarios, sesiones, reseñas, puntos)
│   ├── community_routes.py    # Endpoints /community/*
│   ├── pipeline.py            # Pipeline batch: sentimiento + análisis IA de una reseña por cafetería
│   ├── review_summary.py      # Resume los aspectos analizados por NVIDIA por cafetería
│   ├── create_sample.py       # Genera la muestra de 300 reseñas
│   ├── ubicaciones.py         # Geocodificación con Nominatim (OpenStreetMap)
│   └── ubicaciones_geoapify.py    # Geocodificación con Geoapify
├── web/                       # Páginas de Streamlit
│   ├── cliente_api.py         # Cliente HTTP genérico (/health, /metrics, /analyze, /recommend, /cafes)
│   ├── navegacion.py, estilos.py
│   ├── inicio.py, club.py, etapas.py, blog.py, participacion.py
│   ├── rankings.py            # Página Ranking (consume /rankings)
│   ├── opinion.py             # Página Tu opinión (consume /analyze)
│   ├── comunidad.py           # Página Club COFI (consume /community/*)
│   ├── monitorizacion.py      # Página Estado (consume /health y /metrics)
│   └── cafeterias/
│       ├── explorar.py        # Página Cafeterías (tarjetas de modos + COFI Match)
│       ├── match.py           # Asistente COFI Match (consume /recommend)
│       ├── resultados.py      # Pinta los resultados de la recomendación
│       ├── catalogo.py        # Catálogo de cafeterías (consume GET /cafes)
│       ├── ficha.py           # Ficha de una cafetería (consume GET /cafes/<id>)
│       └── cliente_api.py     # Cliente para /recommend
├── static/                    # CSS e imágenes de la web
├── .streamlit/config.toml     # Tema de colores de Streamlit
├── docs/capturas/             # Capturas de la web funcionando contra la API
├── data/                      # Datos (ver sección 4.1)
├── models/                    # model.joblib y vectorizer.joblib ya entrenados
├── outputs/metrics.json       # Métricas del modelo incluido
├── tests/                     # pytest
├── .github/workflows/ci.yml   # GitHub Actions
├── Dockerfile, docker-compose.yml, .dockerignore, render.yaml
├── requirements.txt, .env.example, .gitignore
├── AI_USAGE.md
└── README.md
```

La idea de la separación es que la web no tenga lógica de modelos ni lea los datos por su cuenta: todo lo que tiene que ver con el modelo, la IA y los datos pasa por la API. Al principio el catálogo y la ficha leían el CSV directamente desde Streamlit, pero lo cambié para que también usen la API (`/cafes`). Solo si la API no responde, esas dos páginas leen el CSV como plan B y lo avisan en pantalla.

---

## 4. El pipeline paso a paso

### 4.1. Ingesta

**Origen.** Los datos son del dataset *TripAdvisor Restaurant Reviews* publicado en Zenodo (ver sección 16). Me quedé con los ficheros de Madrid (`items.pkl` y `reviews.pkl`), los uní por `itemId` y en el Proyecto I los limpié y filtré para quedarme solo con cafeterías. El resultado de ese trabajo previo es el CSV que uso aquí.

**Ficheros de `data/`:**

| Fichero | Qué contiene | Quién lo usa |
|---|---|---|
| `cafeterias_limpias.csv.gz` | Dataset completo: **103.082 reseñas de 760 cafeterías**, 16 columnas (`reviewId`, `userId`, `itemId`, `titulo_review`, `texto_review`, `fecha_review`, `rating_review`, `language`, `images`, `url_review`, `name`, `city`, `priceInterval`, `url_cafeteria`, `rating_cafeteria`, `categorias`). Va comprimido con gzip (21 MB en vez de 70 MB) porque GitHub avisa con ficheros de más de 50 MB; pandas lo lee directamente sin descomprimir | Entrenamiento, recomendador, catálogo, fichas |
| `cafeterias_muestra.csv` | 300 reseñas reales de 145 cafeterías, elegidas con `create_sample.py` para que salgan ejemplos de todos los modos | Se usa automáticamente si no está el completo; también para ahorrar memoria |
| `rankings.json` | Los 10 rankings generados con NVIDIA real el 29/11/2026 | `GET /rankings` |
| `cofi.db` | Base de datos SQLite del Club COFI. Antes de entregar quité mis datos personales y la dejé con un usuario de demo (`demo@cofi.app` / `cofi2026`) con dos reseñas | `/community/*` |
| `cafeterias_ubicaciones.csv` | 25 cafeterías geocodificadas (dirección, barrio, distrito, lat/lon) con estado `revisar` | De momento solo se genera, no se usa en la web |

Qué fichero se usa lo decide un solo sitio, `starter/rutas.py`, en este orden: la variable `CAFES_DATA_PATH` si está puesta, `data/cafeterias_limpias.csv` (por si alguien lo tiene descomprimido), `data/cafeterias_limpias.csv.gz` y, si no hay nada, la muestra. Antes cada fichero tenía la ruta escrita a mano, y al comprimir el dataset tuve que juntarlo todo en una función; así además el proyecto sigue funcionando aunque alguien clone el repo sin el dataset grande.

**Ubicaciones (Geoapify / Nominatim).** `starter/ubicaciones_geoapify.py` coge las cafeterías que aún no tienen dirección, consulta la API de geocodificación de Geoapify con `"<nombre>, Madrid, España"` (filtro de país `es`, sesgo de proximidad al centro de Madrid, 5 resultados), y solo acepta un resultado si el nombre normalizado (sin tildes ni mayúsculas) coincide exactamente, la ciudad es Madrid y tiene calle. Si lo acepta lo marca como `revisar` (porque quería revisarlo a mano) y si no, `no_encontrado`. Va en lotes de 20 y guarda en un `.tmp` que luego renombra para no corromper el CSV si se corta. `starter/ubicaciones.py` hace lo mismo con Nominatim de OpenStreetMap, respetando que pide un `User-Agent` identificable (`COFI_USER_AGENT`). Las claves van en `.env`.

**Reseñas del Club COFI.** `actualizar_resenas.py` lee las reseñas que han escrito los usuarios en el club (`cofi.db`), les copia los metadatos de la cafetería (nombre, ciudad, precio, URL, valoración, categorías), les pone un `reviewId` tipo `cofi_<id>` y genera `data/cafeterias_actualizadas.csv` con las originales + las nuevas, sin duplicados. Es la forma de cerrar el ciclo: el producto genera datos nuevos que pueden volver al modelo.

### 4.2. Limpieza, validación y preparación

Lo que hace el código de verdad, en orden:

1. **`CafeLoader.load_csv`**: comprueba que el fichero existe (si no, `FileNotFoundError` con la ruta) y lo lee con pandas. Para entrenar lee todas las columnas, pero **la API solo carga las que usa de verdad**. Lo hice para que cupiera en Render Free (ver sección 14):
   - **Columnas que carga la API (12 de 16):** `reviewId`, `itemId`, `texto_review`, `rating_review`, `language`, `url_review`, `name`, `city`, `priceInterval`, `url_cafeteria`, `rating_cafeteria` y `categorias`. Las busqué con grep en `starter/`, `app/` y `web/`.
   - **Las que no carga:** `userId`, `titulo_review`, `fecha_review` e `images`, porque no se usan en ningún sitio. `url_review` casi la quito, pero el buscador la usa como ejemplo en su agregación y, si falta, peta.
   - **Categorías:** `name`, `city`, `priceInterval`, `categorias`, `url_cafeteria` y `language` se cargan como tipo `category`. Son textos que se repiten en cada reseña (solo hay 760 cafeterías, 1 ciudad, 3 rangos de precio, 70 combinaciones de categorías y 27 idiomas), así que pandas guarda cada valor una vez y en cada fila solo un código. `itemId` lo dejé como número: ya ocupa poco y se convierte a texto y se cruza con otras tablas en muchos sitios, así que no merecía la pena arriesgarse.
   - Si al CSV le falta alguna columna (los tests usan CSV pequeños), simplemente no se lee y no da error.
2. **`CafeValidator.validate_columns`**: exige que estén `texto_review`, `rating_review` e `itemId`; si falta alguna lanza `ValueError` diciendo cuáles.
3. **`CafeValidator.remove_empty_reviews`**: elimina reseñas sin texto (`dropna` en `texto_review`).
4. **`DataPreparation.prepare`** (solo para entrenar):
   - se queda con `texto_review` y `rating_review` y quita filas con nulos,
   - **elimina textos duplicados** para que la misma reseña no caiga a la vez en train y test (de 103.082 pasan a 103.055),
   - crea la etiqueta `sentimiento` a partir de la nota (que en el dataset viene en escala 10-50):

| `rating_review` | Sentimiento | Reseñas tras deduplicar |
|---|---|---:|
| 10 o 20 | negativo | 16.665 |
| 30 | neutro | 12.532 |
| 40 o 50 | positivo | 73.858 |

Como se ve, las clases están bastante desequilibradas (72 % positivas), y eso explica luego las métricas.

Los duplicados solo se quitan para entrenar. Para los perfiles y las recomendaciones uso todas las reseñas.

### 4.3. Features

Hay dos tipos de features:

- **Texto → TF-IDF** (`TfidfVectorizer(max_features=10000)`), ajustado solo con el conjunto de entrenamiento. Es la entrada del clasificador y, además, el mismo vectorizador lo reutilizo en el buscador de reseñas (así no tengo que entrenar otro).
- **Perfil de cada cafetería** (`CafeProfiles`), que se calcula agrupando sus reseñas:
  - `num_resenas` y `valoracion_media` (la media de `rating_review` dividida entre 10, para tenerla en escala 1-5),
  - para 12 características, cuántas reseñas las mencionan. Cada característica es una expresión regular sobre el texto en minúsculas. Por ejemplo `focus_tranquilo` busca "sitio tranquilo", "poco ruido", "ideal para concentrarse"..., `focus_trabajar` busca "ideal para estudiar", "buen wifi", "hay enchufes"..., `trending_matcha` busca "matcha", "flat white", "café de especialidad"... y cada una positiva tiene su negativa (`focus_ruidoso`, `focus_no_trabajar`, `social_mal_ambiente`, `social_no_grupos`),
  - si una reseña activa a la vez la versión positiva y la negativa (por ejemplo "tranquilo" y "mucho ruido"), **la positiva no se cuenta**, para no premiar señales contradictorias,
  - una reseña de ejemplo (220 caracteres) por característica, para poder enseñarla.

### 4.4. Modelo e IA

Ver secciones 5, 6 y 7.

### 4.5. Pipeline batch (`starter/pipeline.py`)

Además de la API, hay un pipeline por lotes que junta las piezas: carga y valida las reseñas, coge **una reseña por cafetería** (760), predice su sentimiento con el modelo sklearn, le pide a la IA (o al mock) los aspectos (ruido, ambiente, bebidas, comida, precio, comodidad, atención) y guarda todo en `outputs/resultados_pipeline_<modo>.csv`. Va dejando logs de progreso cada 50 reseñas. En modo `real` lo limito a 5 reseñas para no gastar llamadas. Después, `starter/review_summary.py` cuenta por cafetería cuántas opiniones positivas y negativas hay de cada aspecto (`outputs/resumen_opiniones.csv`).

Con el dataset completo en mock tarda unos 2,5 segundos en procesar las 760 cafeterías.

---

## 5. El modelo de scikit-learn

**Qué predice:** el sentimiento de una reseña (`negativo`, `neutro`, `positivo`) a partir de su texto.

**Algoritmo:** `TfidfVectorizer(max_features=10000)` + `LogisticRegression(max_iter=1000)` (resto de hiperparámetros por defecto: solver `lbfgs`, `C=1.0`, sin `class_weight`).

En el Proyecto II probé también un Random Forest, pero me quedé con la regresión logística porque daba mejores resultados en validación y es mucho más ligera (entrena en segundos y el `.joblib` ocupa unos 240 KB).

**Cómo se entrena** (`python -m starter.train`):

1. Carga, valida y prepara los datos como en la sección 4.2.
2. Divide **estratificado** en 60 % train / 20 % validación / 20 % test con `random_state=42` (61.833 / 20.611 / 20.611 reseñas).
3. Ajusta el TF-IDF solo con train y entrena la regresión logística.
4. Evalúa en validación y test: accuracy, F1-macro, `classification_report` y matriz de confusión.
5. Guarda `models/model.joblib`, `models/vectorizer.joblib` y `outputs/metrics.json`.

**Métricas reales.** He vuelto a evaluar el modelo que está en `models/` sobre la misma partición y he vuelto a entrenarlo desde cero para comprobar que se reproduce:

| | Validación | Test |
|---|---:|---:|
| Accuracy (modelo incluido en `models/`) | 0,8502 | 0,8523 |
| F1-macro (modelo incluido en `models/`) | 0,6859 | 0,6876 |
| Accuracy (reentrenado ahora, sklearn 1.9.1) | 0,8504 | 0,8517 |
| F1-macro (reentrenado ahora, sklearn 1.9.1) | 0,6861 | 0,6866 |

Las diferencias en el cuarto decimal vienen de la versión de las librerías. El entrenamiento completo tarda unos 7 segundos.

Detalle por clase en test (modelo incluido):

| Clase | Precision | Recall | F1 | Soporte |
|---|---:|---:|---:|---:|
| negativo | 0,821 | 0,771 | 0,795 | 3.333 |
| neutro | 0,556 | 0,249 | 0,344 | 2.507 |
| positivo | 0,879 | 0,973 | 0,923 | 14.771 |

Matriz de confusión en test (filas = real, columnas = predicho, orden negativo/neutro/positivo):

```
[[ 2569   240   524]
 [  420   625  1462]
 [  140   259 14372]]
```

Lo que me dicen estos números: el modelo va bien con positivas y negativas, pero **las neutras las confunde mucho** (sobre todo con positivas). Tiene sentido, porque una reseña de 3 estrellas suele mezclar cosas buenas y malas, y además es la clase con menos ejemplos. Para lo que lo uso en el recomendador (quedarme con reseñas positivas como evidencia) me vale, porque la precisión de la clase positiva es alta.

**Inferencia:** `SentimentPredictor` (en `starter/predict.py`) carga los dos `.joblib` y tiene `predict(texto)` para una reseña y `predict_reviews(df)` para un DataFrame. Desde fuera se usa con `POST /analyze`.

---

## 6. Cómo funciona el recomendador

Toda la recomendación pasa por `POST /recommend`, que según lo que le llegue elige uno de estos cuatro caminos (lógica en `app/routers/recommend.py`):

| Petición | Modo IA | Motor que se usa |
|---|---|---|
| hay texto | `real` | Motor inteligente (`recommend_intelligent`) |
| `mode = "libre"` | `mock` | Búsqueda libre del Proyecto II (`recommend_from_text`) |
| modo + preferencias + texto | `mock` | Ranking híbrido de COFI Match (`recommend_match`) |
| modo + preferencias, sin texto | cualquiera | Recomendación por modo (`recommend`) |

`RecommendationService` carga el CSV (solo las columnas que hacen falta, ver 4.2) y calcula los perfiles **una sola vez** (la primera petición), y el buscador de reseñas también se crea bajo demanda.

### 6.1. Recomendación por modo (`CafeRecommender.recommend`)

Cada modo tiene dos preferencias, y cada preferencia apunta a una característica positiva y, a veces, a su negativa:

| Modo | Preferencia | Señal positiva | Señal negativa |
|---|---|---|---|
| focus | quiet | `focus_tranquilo` | `focus_ruidoso` |
| focus | work | `focus_trabajar` | `focus_no_trabajar` |
| social | chat | `social_ambiente` | `social_mal_ambiente` |
| social | friends | `social_grupos` | `social_no_grupos` |
| trendy | coffee | `trending_matcha` | - |
| trendy | brunch | `trending_brunch` | - |
| surprise | original | `discovery_original` | - |
| surprise | hidden | `discovery_escondido` | - |

Pasos:

1. Me quedo con cafeterías con **al menos 10 reseñas**.
2. **Puntuación base**: media bayesiana de la valoración, para que una cafetería con 3 reseñas de 5 estrellas no gane a una con 800 de 4,5:
   `score_base = (n · media + 20 · media_global) / (n + 20) / 5 · 100`
3. **Compatibilidad** de cada preferencia:
   - con señal negativa: `(pos − neg) / (pos + neg + 5)` (va de −1 a 1),
   - sin señal negativa: `pos / (pos + 10)`.
   Si se eligen varias preferencias, se hace la media.
4. `score = score_base + 15 · compatibilidad`, y además en *trendy* sumo hasta 5 puntos por popularidad (número de reseñas) y en *surprise* hasta 5 puntos por lo contrario, para premiar sitios menos conocidos.
5. Quito las cafeterías sin ninguna evidencia y ordeno por compatibilidad y después por score.

Ejemplo real con el dataset completo (`focus` + `quiet`, `work`): La Bicicleta Cafe, Cafe de la Luz, Monkee Koffee, Federal Cafe, La General.

### 6.2. Búsqueda libre (`recommend_from_text` + `ReviewSearch.rank_cafes`)

1. La IA interpreta la petición en 5 preferencias booleanas (`quiet`, `work`, `wifi`, `matcha`, `brunch`). En mock se hace buscando palabras clave.
2. Amplío la consulta original con palabras asociadas a las preferencias activas (por ejemplo `work` añade "estudiar trabajar ordenador portátil").
3. `ReviewSearch` vectoriza la consulta con el TF-IDF y calcula la **similitud coseno** con todas las reseñas.
4. Me quedo con las **3.000 reseñas más parecidas** con similitud > 0 y les paso el **clasificador de sentimiento**: solo cuentan las que el modelo predice como **positivas** (una reseña que dice "imposible estudiar aquí" se parece a "estudiar" pero no es una recomendación).
5. Cojo como mucho las **3 reseñas más parecidas por cafetería** y exijo que la cafetería tenga al menos 5 reseñas en total.
6. Puntuación suavizada para que una sola reseña muy parecida no dispare a una cafetería: `score = (k_rel · sim_media + 3 · sim_media_global) / (k_rel + 3)`, donde `sim_media_global` es la media de similitud de las reseñas que han quedado tras el paso 5.
7. Combino relevancia y calidad: `final_score = 0,7 · (score / score_max) + 0,3 · score_base / 100`.
8. Para cada una de las 5 mejores, la IA escribe una explicación a partir de la reseña real que mejor encaja.

Los pesos 70/30 los elegí a ojo probando consultas; no los he optimizado con una evaluación formal. La puntuación final es un valor para ordenar, no una probabilidad.

#### Cómo está hecho el buscador por dentro (y por qué lo cambié)

Al principio `ReviewSearch` era muy directo: calculaba `cosine_similarity` contra todas las reseñas, copiaba el DataFrame entero de 103.000 reseñas para añadirle la columna de similitud, lo ordenaba entero, y pasaba por el modelo de sentimiento **todas** las reseñas con similitud > 0. Eso son decenas de miles en cada búsqueda (por ejemplo 47.258 para "tranquila para estudiar con enchufes"). Funcionaba, pero era lo que disparaba la memoria en Render (sección 14). Lo cambié así:

- **Sin copias del DataFrame.** La similitud se queda en un array de numpy. Con `np.argpartition` saco las posiciones de las mejores reseñas sin ordenar todo, y solo con esas construyo un DataFrame pequeño. Si hay empates manda la posición en el CSV, para que el orden sea siempre el mismo.
- **Coseno sin copiar la matriz.** El TF-IDF ya sale normalizado (norma L2), así que el coseno es simplemente el producto escalar. `cosine_similarity` volvía a normalizar y para eso copiaba la matriz entera en cada búsqueda.
- **Sentimiento solo de las candidatas.** El modelo solo ve las 3.000 reseñas más parecidas (`CANDIDATOS_SENTIMIENTO` en `starter/review_search.py`), no todas.
- **Libero lo temporal** (el vector de la consulta, el producto y el array de similitudes) en cuanto deja de hacer falta, y las reseñas totales por cafetería las calculo una sola vez al crear el buscador.

**Las fórmulas y los pesos no cambian:** siguen siendo como mucho 3 reseñas por cafetería, un mínimo de 5 reseñas en total, el suavizado con k = 3 y el 70/30. Antes de tocar nada guardé el top-5 de cuatro búsquedas en modo libre y después lo comparé:

| Búsqueda | Top-5 antes y después | ¿Cambia? |
|---|---|---|
| "tranquila para estudiar con enchufes" | Federal Cafe, La Bicicleta Cafe, La Ciudad Invisible, Little Big Cafe, Lolina Vintage Cafe | No |
| "brunch con amigos" | Brunch Club Cafe, Zenith Brunch & Cocktails - Valverde, Bendita Locura Coffee & Dreams, Mur Cafe, Panela & Co | No |
| "matcha y especialidad" | HanSo Cafe, Zenith Brunch & Cocktails - Valverde, El Perro de Pavlov, Mistura Ice Cream, Sweet Studio | No |
| "terraza en Malasaña" | Vacaciones Cocktail Bar, Lolina Vintage Cafe, Pepe Botella, La Cocina de mi Vecina, Toma Cafe | No |

Hay un matiz que vi al mirar el ranking interno de `rank_cafes`, antes de combinarlo con la valoración. Los scores suben un poco porque `sim_media_global` ahora se calcula solo con las 3.000 candidatas, que son las más parecidas, y sale más alta. A todas las cafeterías con 3 reseñas relevantes les sube lo mismo, así que entre ellas el orden no cambia. A las que tienen 1 o 2 les sube algo más. Por eso en "estudiar" Santa Gloria (2 reseñas relevantes) pasa del puesto 11 al 4 de ese ranking interno, pero el top-5 final sigue igual. En "matcha y especialidad", que solo tiene 442 reseñas con similitud > 0, sale exactamente igual, scores incluidos. Además va más rápido: "brunch con amigos" pasó de 2,3 s a 0,2 s.

### 6.3. Ranking híbrido de COFI Match (`recommend_match`)

Es lo que usa el asistente por pasos cuando hay modo, preferencias y texto:

1. Ranking por modo (6.1) y ranking por texto (6.2), cada uno con hasta 100 candidatas, y uno los dos conjuntos.
2. `puntos_modo` = compatibilidad pasada a [0, 1]; `puntos_texto` = score de similitud normalizado por el máximo; `puntos_valoracion` = valoración / 5.
3. `score_match = 0,50 · modo + 0,35 · texto + 0,15 · valoración`.
4. Si el texto indica que busca algo barato (expresiones como "barato", "económico", "asequible", "presupuesto"...), miro el `priceInterval` del CSV ($ = 1, $$ = 0,5, $$$ = 0) y recalculo `score_match = 0,6 · score_match + 0,4 · precio`.
5. Explicación con IA usando una reseña real de cada cafetería.

### 6.4. Motor inteligente (solo con NVIDIA real)

Es la parte de la que estoy más contenta, porque permite peticiones abiertas:

1. `extract_preferences`: la IA separa la petición en preferencias libres ("ambiente tranquilo", "disponibilidad de enchufes", "ambiente estilo Harry Potter"...).
2. `expand_preferences`: para cada preferencia genera de 4 a 6 términos de búsqueda en español e inglés.
3. `search_preferences`: busco reseñas para cada término y agrupo por cafetería; cada candidata guarda hasta 3 reseñas de evidencia por preferencia. Ordeno por cobertura (cuántas preferencias tienen evidencia) y similitud y me quedo con 15.
4. `evaluate_candidates`: la IA lee las evidencias y, para cada preferencia y cafetería, dice si está `confirmed`, `partial`, `mixed`, `unknown` o `contradicted`.
5. Calculo la compatibilidad con pesos 1 / 0,5 / 0,25 / 0 / 0, la cobertura de evidencia (% de preferencias que no son `unknown`) y ordeno por compatibilidad, menos contradicciones, más confirmadas y similitud.
6. `generate_recommendation_texts`: la IA redacta una explicación natural; si falla, uso una explicación generada por código ("Las reseñas respaldan estas preferencias: ...").

La IA no inventa cafeterías ni puntuaciones: los candidatos salen siempre de la búsqueda en reseñas reales y la puntuación la calcula mi código.

---

## 7. IA generativa (NVIDIA) y modo mock

- **Proveedor:** API de NVIDIA (`https://integrate.api.nvidia.com/v1`) a través del SDK `openai`, porque el endpoint es compatible con OpenAI.
- **Modelo:** el de `NVIDIA_MODEL` (por defecto `nvidia/nemotron-3.5-super-vl-120b-a12b`), con `temperature=0.1`.
- **Código:** `starter/ia_client.py`, clase `AIClient`.
- **Robustez:** se pide JSON, se limpian las marcas de Markdown, se valida la estructura y se reintenta hasta 3 veces si la respuesta se corta o no es un JSON válido. Los errores de conexión se convierten en `RuntimeError`, que la API devuelve como 503.

Métodos: `analyze_review`, `interpret_preferences`, `extract_preferences`, `expand_preferences`, `evaluate_candidates`, `generate_recommendation_texts`, `explain_recommendation`.

**Cambiar entre mock y real** con la variable `MODO_IA`:

| `MODO_IA` | Qué pasa |
|---|---|
| `mock` (por defecto) | No hay llamadas de red. Los aspectos de una reseña se detectan por palabras clave (ver abajo), las preferencias también, la evaluación devuelve `unknown` y las explicaciones son una frase fija. Es lo que usan los tests, el CI y Docker por defecto |
| `real` | Llama a NVIDIA. Necesita `NVIDIA_API_KEY`; si falta, `AIClient` lanza un error al crearse |

**El mock del análisis de reseñas.** Al principio devolvía `no_mencionado` en los siete aspectos, y en la página "Tu opinión" quedaba muy pobre. Lo cambié por un análisis sencillo por reglas (`analisis_mock` en `ia_client.py`): parto la reseña en frases (por comas, puntos, "pero" y "aunque"), busco en cada frase palabras de cada aspecto ("ruido", "tranquilo"... para ruido; "camarero", "amable"... para atención) y decido la polaridad contando palabras positivas y negativas de esa frase, dándole la vuelta si hay una negación ("no estaba bueno"). Por ejemplo, *"El café estaba buenísimo y el personal muy amable, aunque había mucho ruido"* sale con bebidas y atención positivas y ruido negativo. Es mucho más tonto que el LLM, pero devuelve exactamente el mismo formato, es determinista (va bien para los tests) y no gasta llamadas.

Por qué el mock está justificado: deja probar todo el flujo sin clave, sin coste y sin depender de la red, y la interfaz es la misma que en real (mismos métodos y mismos formatos de salida), así que para pasar a producción solo hay que cambiar la variable de entorno. Lo comprobé en real en su momento (pipeline con 5 reseñas, todas con HTTP 200; recomendador libre e inteligente; y la generación de `rankings.json`).

El `.env` se busca en la carpeta del proyecto y, si no está, en la carpeta padre. Las variables que ya existan en el entorno (Docker, Render) tienen prioridad.

---

## 8. Los extras que añadí

### Rankings

En `starter/ranking_service.py` hay 10 categorías (estudiar, brunch, café de especialidad, románticas, amigos, repostería, matcha, originales, calidad-precio y joyas escondidas), cada una con un título, un icono, una descripción y una **consulta en lenguaje natural**. `python generar_rankings.py` fuerza `MODO_IA=real`, pasa cada consulta por el motor inteligente (6.4), numera las 10 primeras y lo guarda todo en `data/rankings.json` con la fecha y el proveedor. La API solo lee ese JSON (`GET /rankings`), así que la página carga al momento y no gasta llamadas a la IA en cada visita. El fichero actual se generó con NVIDIA real y tiene 10 cafeterías por categoría.

### Club COFI (comunidad)

`starter/community_service.py` guarda en SQLite tres tablas: `users`, `reviews` y `sessions`.

- Registro con validación de nombre, correo y contraseña (8 a 128 caracteres). La contraseña se guarda con hash (`werkzeug.security`).
- Login: genera un token aleatorio (`secrets.token_urlsafe`) válido 1 día; en la base de datos solo se guarda su SHA-256.
- Las peticiones protegidas mandan `Authorization: Bearer <token>`.
- Cada reseña (1 a 5 estrellas, 20 a 3000 caracteres, una por cafetería y usuario) suma **50 puntos** en la misma transacción.
- Niveles: Coffee Lover (< 200), Coffee Explorer (< 500), Coffee Master (≤ 1000) y Coffee Legend.

### Tu opinión

Página donde escribes una reseña y la API te devuelve el sentimiento (modelo sklearn) y los 7 aspectos (IA).

### Catálogo y ficha

El catálogo lista todas las cafeterías con su valoración, precio y categorías; la ficha enseña estadísticas, dos reseñas (primero en español, porque el dataset tiene reseñas en varios idiomas), el enlace a TripAdvisor y un registro/votación **de demostración** (solo en la sesión, no se guarda). La imagen de portada de la ficha es una ilustración generada con IA, no una foto del local.

Los datos salen de `GET /cafes` y `GET /cafes/<id>` (`starter/catalog_service.py`). El servicio reutiliza el DataFrame que ya tiene cargado el recomendador en vez de leer el CSV otra vez, para no tener el dataset dos veces en memoria.

### Blog, etapas y participación

Contenido estático de la portada: carrusel de fotos del blog, las tres etapas de la plataforma (encuentra tu lugar, recomienda y participa, consigue puntos) y un formulario de participación para cafeterías o colaboradores.

---

## 9. La API

Hecha con **Flask** (`api.py`), con los routers como *blueprints*. Los servicios pesados (modelo y dataset) se cargan bajo demanda, la primera vez que se usan. Cada respuesta de `/analyze` y `/recommend` lleva un `request_id` y la latencia, y los errores se devuelven como JSON (400 entrada inválida, 503 si falla una dependencia como NVIDIA, 500 error interno).

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Comprueba que existen el dataset, el modelo y el vectorizador. 200 `ok` o 503 `degraded` |
| GET | `/metrics` | Peticiones por endpoint, latencia media, códigos de estado, errores 5xx, uptime, modo IA, info del modelo y de los datos, y los últimos 50 logs |
| POST | `/analyze` | `{"text": ...}` → sentimiento (sklearn) + aspectos (IA) |
| POST | `/recommend` | `{"mode", "preferences", "text"}` → recomendaciones (ver tabla de la sección 6) |
| GET | `/cafes` | Catálogo de las 760 cafeterías (nombre, ciudad, valoración, precio, categorías, nº de reseñas). Admite `?q=` para buscar por nombre |
| GET | `/cafes/<itemId>` | Ficha de una cafetería: datos, estadísticas (nº de reseñas y media) y dos reseñas. 404 si no existe |
| GET | `/rankings` | Todos los rankings de `rankings.json` |
| GET | `/rankings/<categoria>` | Un ranking (404 si no existe la categoría) |
| POST | `/community/register` | Crea usuario y devuelve token |
| POST | `/community/login` | Devuelve token |
| POST | `/community/logout` | Cierra la sesión |
| GET | `/community/profile` | Perfil, puntos, nivel y reseñas del usuario (token) |
| GET | `/community/cafes` | Lista de cafeterías (id y nombre) |
| POST | `/community/reviews` | Publica una reseña y suma puntos (token) |

Ejemplos (con la API en `http://localhost:8000`):

```bash
curl http://localhost:8000/health
# {"checks":{"api":true,"data":true,"model":true,"vectorizer":true},"status":"ok"}

curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "Sitio tranquilo, el café buenísimo y la atención muy amable"}'
# {"sentiment":"positivo","features":{...},"provider":"mock","model":"sklearn","request_id":"...","latency_ms":60.5,...}

curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"mode": "focus", "preferences": ["quiet", "work"]}'

curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"mode": "libre", "text": "cafetería tranquila para estudiar con buen matcha"}'

curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"mode": "focus", "preferences": ["quiet"], "text": "que sea barata y tenga enchufes"}'

curl "http://localhost:8000/cafes?q=bicicleta"
# {"cafes":[{"itemId":"4756767","name":"La Bicicleta Cafe","n_reviews":1033,"rating":3.5,...}],"total":1}

curl http://localhost:8000/cafes/4756767
# {"cafe":{...},"stats":{"media":3.64,"reviews":1033},"reviews":[{"rating":...,"texto":"..."}, ...]}

curl -X POST http://localhost:8000/community/login \
  -H "Content-Type: application/json" \
  -d '{"email": "demo@cofi.app", "password": "cofi2026"}'
# {"token":"..."}

curl http://localhost:8000/rankings/brunch
curl http://localhost:8000/metrics
```

Con el dataset completo, la primera recomendación tarda 2 a 4 segundos (carga del CSV y cálculo de perfiles) y las siguientes son mucho más rápidas.

---

## 10. El dashboard / web

`dashboard.py` monta la web: aplica los estilos de `static/`, pinta el menú y decide qué página enseñar según el parámetro `?pagina=` de la URL. Todas las llamadas al backend van a la URL de la variable **`API_URL`** (por defecto `http://127.0.0.1:8000`), así que la misma web sirve en local, en Docker o apuntando a una API desplegada.

**Línea de producto** (explorar datos, lanzar predicciones y ver resultados):

| Página | URL | Qué hace | Cómo obtiene los datos |
|---|---|---|---|
| Inicio | `?pagina=inicio` | Portada, cómo funciona, puntos y niveles, etapas, blog, participación | Estático |
| Cafeterías | `?pagina=explorar` | Elegir modo y pasar por el asistente COFI Match; enseña las recomendaciones con su explicación | `POST /recommend` |
| Catálogo | `?pagina=catalogo` | Todas las cafeterías, con buscador y paginación | `GET /cafes` |
| Ficha | `?pagina=ficha&id=<itemId>` | Ficha de una cafetería | `GET /cafes/<id>` |
| Ranking | `?pagina=ranking` | Podio y lista de cada ranking temático | `GET /rankings` |
| Tu opinión | `?pagina=opinion` | Analizar una reseña | `POST /analyze` |
| Club COFI | `?pagina=comunidad` | Registro, login, perfil, publicar reseñas, puntos (usuario de demo: `demo@cofi.app` / `cofi2026`) | `/community/*` |
| Blog | `?pagina=blog` | Artículos y carrusel | Estático |

**Línea de operación:**

| Página | URL | Qué hace |
|---|---|---|
| Estado | `?pagina=estado` | Estado general y comprobaciones de `/health`; métricas de `/metrics` (peticiones, errores 5xx, uptime, modo IA, tabla de latencias por endpoint); estado del modelo (fichero, fecha, si está cargado, clases, tamaño del vocabulario) y de los datos (CSV usado, reseñas y cafeterías cargadas, fecha de `rankings.json`); y una tabla con los **logs recientes** de la API |

**Evidencia de que la web usa el backend real:** ver la sección 15 (capturas y cómo comprobarlo).

---

## 11. Instalación y uso

Todo se ejecuta desde la carpeta `Proyecto_iii`. Lo he probado con Python 3.13 (y en mi ordenador con 3.14 usando `uv`).

### Instalar

```bash
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env             # y rellenar si se quiere usar NVIDIA real
```

### Entrenar

Necesita el dataset completo (`data/cafeterias_limpias.csv.gz`, que ya está en el repo).

```bash
python -m starter.train
```

Sobrescribe `models/*.joblib` y `outputs/metrics.json`. No hace falta para usar la app, porque los modelos ya están en el repo.

### Inferir

```bash
# Una reseña desde Python
python -c "from starter.predict import SentimentPredictor; print(SentimentPredictor().predict('El café buenísimo y el sitio precioso'))"

# Desde la API
curl -X POST http://localhost:8000/analyze -H "Content-Type: application/json" -d '{"text": "Tardaron una hora y el camarero fue muy borde"}'

# Pipeline batch (una reseña por cafetería)
MODO_IA=mock python -m starter.pipeline

# Perfiles de cafeterías -> outputs/perfiles_cafeterias.csv
python -m starter.profiles

# Recomendador por terminal (el del Proyecto II)
MODO_IA=mock python -m starter.recommender
```

### Arrancar la API

```bash
python api.py                                         # desarrollo, puerto 8000 (o $PORT)
gunicorn api:app --bind 0.0.0.0:8000 --workers 1 --threads 4 --timeout 180   # como en producción
```

Comprobar: `curl http://localhost:8000/health`.

### Arrancar el dashboard

En otra terminal, con la API encendida:

```bash
API_URL=http://localhost:8000 streamlit run dashboard.py
```

Se abre en `http://localhost:8501`.

### Otros scripts

```bash
python generar_rankings.py                 # regenera rankings.json (necesita NVIDIA real)
python actualizar_resenas.py               # añade las reseñas del club al dataset
python -m starter.review_summary           # tras el pipeline en modo real
python -m starter.create_sample            # regenera la muestra de 300 reseñas
python -m starter.ubicaciones_geoapify     # necesita GEOAPIFY_API_KEY
```

### Variables de entorno

| Variable | Para qué | Por defecto |
|---|---|---|
| `MODO_IA` | `mock` o `real` | `mock` |
| `NVIDIA_API_KEY` | Clave de NVIDIA (solo en real) | - |
| `NVIDIA_MODEL` | Modelo de NVIDIA | `nvidia/nemotron-3.5-super-vl-120b-a12b` |
| `PORT` | Puerto de la API con `python api.py` | `8000` |
| `CAFES_DATA_PATH` | Dataset que usa la API (opcional) | Automático: `.csv`, `.csv.gz` o muestra (`starter/rutas.py`) |
| `COFI_DB_PATH` | Base de datos del club | `data/cofi.db` |
| `API_URL` | URL de la API que usa el dashboard | `http://127.0.0.1:8000` |
| `GEOAPIFY_API_KEY`, `COFI_USER_AGENT` | Scripts de ubicaciones | - |
| `MALLOC_ARENA_MAX` | No es mía, es de glibc (Linux). Limita las "arenas" de memoria: con varios hilos de gunicorn, cada hilo puede crear la suya y quedarse con memoria que luego no devuelve. Con `2` el proceso ocupa menos. La pongo en `docker-compose.yml` y en `render.yaml`; en Windows no hace nada | Sin poner (glibc usa hasta 8 por núcleo) |

---

## 12. Tests y CI

```bash
python -m pytest -q
```

Último resultado: **68 passed** (en unos 5 segundos). Ningún test llama a NVIDIA (se usa `MODO_IA=mock` o se sustituye la llamada con `monkeypatch`) y pasan también sin el CSV completo, solo con la muestra.

| Fichero | Qué prueba |
|---|---|
| `test_api.py` | `/health` (ok y degradado), `/analyze` (ok, vacío, sin campo, caída de dependencia → 503), `/recommend` (ok, modo inválido, sin texto, caída → 503), `/metrics` (contadores y logs) |
| `test_predict.py`, `test_pipeline.py` | Predicción de sentimiento y pipeline completo en mock sobre datos temporales |
| `test_profiles.py` | Estadísticas y detección de características en perfiles |
| `test_review_search.py` | Búsqueda, una reseña por cafetería, orden del ranking, exclusión de reseñas negativas, búsqueda por preferencias. Desde la optimización también comprueba que el buscador con índices da lo mismo que `cosine_similarity` y ordenar todo, y que el modelo de sentimiento solo recibe las candidatas |
| `test_recommender.py`, `test_recommendation_service.py` | Recomendación libre y ordenación del motor inteligente |
| `test_ia_client.py` | Mock y real simulado: preferencias, expansión, evaluación, JSON inválido, errores de conexión, y el análisis por palabras clave del mock (incluida la negación) |
| `test_rankings.py` | Carga de `rankings.json` y endpoints de rankings |
| `test_catalog.py` | Servicio de catálogo, `GET /cafes` (con y sin búsqueda), `GET /cafes/<id>` (ok y 404), normalización de valoraciones y elección del dataset (variable de entorno y fichero `.gz`) |

**CI:** `.github/workflows/ci.yml` se ejecuta en cada push y pull request con GitHub Actions: instala Python 3.13 y las dependencias, pasa un lint ligero con `ruff` (solo errores de sintaxis y nombres sin definir, para que no rompa por estilo), comprueba que `api` y `dashboard` se importan bien, ejecuta pytest con `MODO_IA=mock` y sube el informe `test-results.xml` como artefacto.

Antes de entregarlo ejecuté en local exactamente los mismos pasos del workflow en un entorno limpio con Python 3.13 (instalar, `ruff`, importar `api` y `dashboard`, pytest) y pasan todos.

> Si el proyecto está dentro de una subcarpeta del repositorio, hay que mover `.github/` a la raíz del repo y poner en `PROJECT_DIR` el nombre de la carpeta, porque GitHub solo lee los workflows de la raíz.

---

## 13. Docker

Hay una sola imagen (`Dockerfile`, basada en `python:3.13-slim`) que sirve para los dos servicios; lo único que cambia es el comando. `docker-compose.yml` levanta los dos y conecta el dashboard con la API por la red interna de Docker (`API_URL=http://api:8000`). El dashboard espera a que el *healthcheck* de la API (`/health`) esté en verde.

```bash
cp .env.example .env              # opcional: MODO_IA=real y NVIDIA_API_KEY
docker compose up --build
```

- API: <http://localhost:8000/health>
- Dashboard: <http://localhost:8501> (la página Estado está en `?pagina=estado`)

Sin compose:

```bash
docker build -t cofi .
docker network create cofi-net
docker run -d --name api --network cofi-net -p 8000:8000 cofi
docker run -d --name dashboard --network cofi-net -p 8501:8501 -e API_URL=http://api:8000 cofi \
  streamlit run dashboard.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
```

La API corre con gunicorn, **1 worker y 4 hilos**: con más workers cada uno cargaría su propia copia del dataset y del modelo. En `docker-compose.yml` la API lleva además `MALLOC_ARENA_MAX=2`, igual que en Render (ver sección 11). Ojo: la base de datos del club vive dentro del contenedor, así que lo que se registre se pierde al borrarlo (se podría montar un volumen y apuntar `COFI_DB_PATH` a él).

---

## 14. Despliegue en Render

**URL de despliegue:** <https://cofi-web.onrender.com>

- **Web (Streamlit):** <https://cofi-web.onrender.com>
- **API (Flask):** <https://cofi-api-8r2m.onrender.com> (por ejemplo <https://cofi-api-8r2m.onrender.com/health>)

**Resumen:** el primer intento en Render con el plan gratuito no aguantaba por memoria y la web daba error 500. En un segundo intento optimicé la carga del dataset y el buscador, medido en local el pico de la API bajó de 640 a 390 MB, por debajo de los 512 MB del plan Free, y ya está desplegado y funcionando (ver "Segundo intento" más abajo). Cuento los dos, porque el primero me sirvió para entender qué fallaba. Además, sigue estando empaquetado con Docker (sección 13).

### Primer intento: cómo lo monté en Render

1. **Subir el proyecto a GitHub** con los modelos (`models/*.joblib`) y los datos que necesita la app.
2. En el panel de Render: **New → Web Service** y **conectar el repositorio de GitHub** (hay que autorizar a Render a leer el repo).
3. Configurar el servicio de la **API**:
   - **Runtime / Environment:** Python 3 (fijando la versión con la variable `PYTHON_VERSION`).
   - **Root Directory:** la carpeta del proyecto, si no está en la raíz del repo.
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn api:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 180`
     Mi API es Flask (WSGI), por eso se sirve con gunicorn y no con uvicorn, que es para apps ASGI tipo FastAPI. Lo importante es escuchar en `0.0.0.0` y en el puerto que Render pasa en `$PORT`.
   - **Health Check Path:** `/health`. Render no da el despliegue por bueno hasta que esa ruta responde 200, y si deja de responder reinicia el servicio.
   - **Variables de entorno:** `MODO_IA` (`mock` para la demo o `real`), `NVIDIA_API_KEY` (como secreto, nunca en el repo), `NVIDIA_MODEL`.
   - **Instance type:** Free (512 MB de RAM, 0,1 CPU, y se duerme tras 15 minutos sin tráfico).
4. Crear un **segundo Web Service** con el mismo repo para el **dashboard**:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `streamlit run dashboard.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
   - **Variable de entorno:** `API_URL` con la URL pública que Render le da a la API (del tipo `https://<nombre-del-servicio>.onrender.com`).
5. Darle a **Deploy** y seguir la pestaña **Logs** de cada servicio: primero sale el build (instalación de dependencias) y luego el arranque.

Todo esto lo he dejado también en `render.yaml` (Blueprint), que describe los dos servicios con sus comandos, el health check y las variables, para poder recrearlo sin ir campo por campo.

### Primer intento: qué pasó

El build terminaba bien y el servicio llegaba a arrancar, porque los modelos y el dataset se cargan bajo demanda y `/health` solo comprueba que existen los ficheros. El problema venía con la primera recomendación: en ese momento la API carga el CSV completo (unas 103.000 reseñas), calcula los perfiles con las expresiones regulares y vectoriza todas las reseñas con el TF-IDF. En la pestaña de eventos y en los logs de Render aparecía el aviso de que la instancia se había quedado sin memoria (*"Ran out of memory (used over 512MB)"*), Render reiniciaba el servicio, y desde el navegador lo que veía era un **error 500** (o que la API dejaba de responder mientras se reiniciaba). A eso hay que sumar que pandas, numpy, scikit-learn, Flask y el SDK de OpenAI ya ocupan bastante solo al importarse.

Después lo medí en local con gunicorn y 1 worker (mirando el `VmRSS` del proceso en `/proc/<pid>/status`) para entenderlo mejor:

| Momento | Memoria del worker |
|---|---:|
| Recién arrancado (solo imports) | ~210 MB |
| Tras la primera recomendación (dataset completo + perfiles) | ~495 MB |
| Tras usar recomendación libre, catálogo, ficha y análisis | ~610 MB |
| Lo mismo con la muestra de 300 reseñas | ~290 MB |

O sea, en cuanto se usa un poco la web se pasa de los 512 MB del plan Free.

### Qué probé y qué se podría probar

- **Un solo worker** de gunicorn (con más, cada worker duplica el dataset en memoria). Ya lo tenía así y no era suficiente.
- **Carga bajo demanda** del modelo y del dataset: ya está hecho (la API arranca rápido y ligera), pero el pico llega igual en la primera petición.
- **No cargar el dataset dos veces:** cuando moví el catálogo a la API (`/cafes`), hice que reutilizara el DataFrame del recomendador en vez de leer el CSV otra vez.
- **Usar un dataset más pequeño** con `CAFES_DATA_PATH=data/cafeterias_muestra.csv`. Así sí cabría, pero el recomendador pasaría de 760 a 145 cafeterías y los resultados empeoran mucho, y no quería enseñar eso.
- **Probar el despliegue antes de configurarlo todo:** lo que aprendí es que conviene mirar la memoria en local antes de elegir el plan. Ahora sé que con `docker stats` o con `/proc/<pid>/status` se ve enseguida si un servicio va a caber.
- Cosas que no llegué a hacer y que serían el siguiente paso: precalcular los perfiles y la matriz TF-IDF y guardarlos en disco (y cargar solo las columnas necesarias del CSV, con tipos más pequeños; esto último sí lo hice en el segundo intento), quitar dependencias que la API no necesita (Streamlit va en el mismo `requirements.txt` que la API) o separar los requirements de la API y del dashboard.
- La solución directa era pasar a un plan de pago con más memoria, pero **no quería pagar** por un proyecto de clase.

En ese momento lo dejé **empaquetado con Docker** y con instrucciones que se pueden reproducir (`docker compose up --build` levanta la API y el dashboard conectados), que es la otra vía que permite el requisito 6. Pero me quedé con la espina y volví a intentarlo.

### Segundo intento: optimización y despliegue

Esta vez, antes de tocar Render, medí bien dónde se iba la memoria. Una sorpresa: con pandas 3 el DataFrame entero solo ocupa unos 82 MB, así que el problema no eran tanto los datos como lo que hacía con ellos en cada petición. Hice tres cambios **sin quitar ninguna reseña** (siguen siendo las 103.082 y las 760 cafeterías):

1. **Cargar solo las columnas necesarias** (12 de 16), con las repetidas como `category` (detalle en la sección 4.2).
2. **Buscador sin copias** y sentimiento solo de las 3.000 reseñas más parecidas, sin cambiar fórmulas ni pesos y comprobando que el top-5 no cambia (sección 6.2).
3. **`MALLOC_ARENA_MAX=2`** en el entorno de la API, para que glibc no fragmente la memoria entre los 4 hilos (sección 11).

**Cómo lo medí.** Para que fuera lo más parecido a Render (Linux, gunicorn con 1 worker y 4 hilos), lo medí en Docker y no en Windows: construí la imagen, arranqué `MODO_IA=mock gunicorn api:app --workers 1 --threads 4 --timeout 180` y lancé con `curl` siempre la misma secuencia: `POST /recommend` en modo focus, `POST /recommend` en modo libre con texto, `GET /cafes`, `GET /cafes/4756767` y `POST /analyze`. Después de cada paso leía en `/proc/<pid>/status` del worker el `VmRSS` (lo que ocupa ahora) y el `VmHWM` (el pico máximo), porque Render mata el servicio en cuanto pasa de 512 MB, aunque sea un momento.

| Momento | Primer intento | Solo columnas + categorías | Segundo intento (todo) |
|---|---:|---:|---:|
| Recién arrancado | 215 MB | 215 MB | 144 MB |
| Tras la recomendación por modo (focus) | 380 MB (pico 453) | 332 MB (pico 408) | 260 MB (pico 337) |
| Tras libre, catálogo, ficha y análisis | **610 MB (pico 640)** | 470 MB (pico 539) | **381 MB (pico 390)** |
| Tras 16 recomendaciones más | - | - | 382 MB (pico 391) |

Solo con las columnas no llegaba (el pico seguía en 539 MB, por encima de 512), y probando `MALLOC_ARENA_MAX=2` solo con eso bajaba a 532 MB, todavía demasiado. Lo que de verdad lo arregló fue el buscador. El arranque también baja (de 215 a 144 MB) porque ya no se importa `sklearn.metrics.pairwise`, que arrastra bastante de scipy. Al final queda un pico de 390 MB, con unos 120 MB de margen, y repitiendo peticiones la memoria se queda estable.

**Pasos en Render** (los mismos de arriba, ahora con el Blueprint):

1. Subir los cambios a GitHub (`main`).
2. En Render: **New → Blueprint**, elegir el repositorio y Render lee `Proyectos/Proyecto_iii/render.yaml`, que crea los dos servicios (`cofi-api` y `cofi-web`) en plan Free con `rootDir: Proyectos/Proyecto_iii`.
3. La API: build `pip install -r requirements.txt`, arranque `gunicorn api:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 180`, health check en `/health`, y las variables `MODO_IA` (en `render.yaml` está `real`, como en mi despliegue; con `mock` funciona sin clave, ver abajo), `MALLOC_ARENA_MAX=2` y `NVIDIA_API_KEY` como secreto.
4. El dashboard: arranque `streamlit run dashboard.py --server.port $PORT --server.address 0.0.0.0 --server.headless true` y `API_URL` con la URL pública de la API. Si el nombre `cofi-api` ya está cogido, Render le añade un sufijo. A mí me pasó: la API quedó en `https://cofi-api-8r2m.onrender.com`, y esa es la que está puesta en `render.yaml`. Si alguien recrea el Blueprint le tocará otra URL, así que tiene que comprobarla en el panel y ponerla en `API_URL`.
5. Comprobar en **Logs** y **Metrics** de la API que tras usar la web la memoria se queda por debajo de 512 MB.

**Cómo está configurado ahora.** En Render la API funciona con **`MODO_IA=real`**, es decir, llamando de verdad a NVIDIA. La clave `NVIDIA_API_KEY` la guardé como secreto en el panel de Render (en *Environment*), nunca en el repositorio: en `render.yaml` va con `sync: false`, que significa que Render la pide a mano y no la lee del fichero. Si en algún momento me quedo sin créditos o quiero enseñarlo sin depender de NVIDIA, basta con cambiar `MODO_IA` a `mock` en *Environment* del servicio de la API; Render lo redespliega solo y no hay que tocar código.

**Ojo con el plan gratuito:** los servicios se duermen tras unos 15 minutos sin uso. La primera visita después tarda alrededor de **un minuto** en despertarlos, y la primera recomendación unos **18 segundos**, porque es cuando la API carga el dataset y calcula los perfiles y el TF-IDF (después ya va rápido). Por eso el cliente del dashboard espera hasta 120 s en `/recommend`. Si al abrir la web parece que no responde, es eso: hay que esperar un poco.

**Lo que comprobé en Render.** Una vez desplegado repetí las mismas pruebas que en local, pero contra las URLs públicas:

- `GET /health` responde ok.
- La recomendación por modo y la búsqueda libre (`POST /recommend`), el catálogo (`GET /cafes`), la ficha de una cafetería (`GET /cafes/<id>`) y el análisis de una reseña (`POST /analyze`) devuelven 200, tanto llamando a la API directamente como usándolos desde la web.
- En `/metrics` aparecían **0 errores 5xx** después de usar todo.
- En los eventos de Render **no hubo ningún reinicio por memoria**, que era justo lo que fallaba en el primer intento.

**URL de despliegue:** <https://cofi-web.onrender.com> (API: <https://cofi-api-8r2m.onrender.com>)

---

## 15. Capturas: evidencia de que la web usa la API

Las capturas de `docs/capturas/` están hechas con la API (gunicorn) y el dashboard (Streamlit) encendidos en local, con `API_URL=http://127.0.0.1:8000` y el dataset completo.

**COFI Match (núcleo del proyecto):** modo *Para estudiar*, prioridades "Silencio y tranquilidad" y "Conexión Wi-Fi", y el texto "con enchufes y wifi, tranquila, por Chamberí". La web llama a `POST /recommend` y pinta las cafeterías que devuelve la API.

![Recomendación](docs/capturas/08_recomendacion.png)

**Página Estado (operación):** comprobaciones de `/health`, métricas de `/metrics` y logs recientes de la API. En la tabla de endpoints se ven las peticiones que acababa de hacer la propia web (`POST /recommend`, `POST /analyze`, `GET /cafes`, `GET /cafes/<item_id>`, `GET /rankings`), y en los logs aparecen `recommend_ok`, `analyze_ok`, `catalogo_ok` y `ficha_ok` con su `request_id` y su latencia. Esa es la prueba de que el dashboard consume el backend real y no datos de mentira.

![Estado](docs/capturas/05_estado.png)

**Tu opinión:** sentimiento con el modelo sklearn y aspectos con la IA (aquí en mock).

![Tu opinión](docs/capturas/07_opinion.png)

Resto de páginas: [inicio](docs/capturas/01_inicio.png), [catálogo](docs/capturas/02_catalogo.png), [ficha](docs/capturas/03_ficha.png), [ranking](docs/capturas/04_ranking.png) y [cafeterías](docs/capturas/06_explorar.png).

**Cómo comprobarlo uno mismo:**

1. Arrancar la API y el dashboard (sección 11 o `docker compose up --build`).
2. Usar la web (una recomendación, analizar una reseña, abrir una ficha).
3. Ir a **Estado** y pulsar "Actualizar estado": el contador de peticiones sube y las acciones aparecen en los logs.
4. Apagar la API y recargar: Cafeterías, Ranking, Tu opinión, Club y Estado avisan de que no pueden conectar, y el catálogo y la ficha avisan de que están usando el CSV como plan B.

---

## 16. Guion de la demo (5-7 minutos)

| Tiempo | Qué enseño |
|---|---|
| 0:00 - 0:45 | Qué es COFI y el esquema de la arquitectura (sección 3): datos → modelo/IA → API → web |
| 0:45 - 1:45 | Datos y modelo: 103.082 reseñas, limpieza, TF-IDF + regresión logística (accuracy 0,85, F1-macro 0,69) y por qué falla en neutras |
| 1:45 - 3:30 | **COFI Match** en la web: modo estudiar + texto libre → recomendaciones con explicación. Abrir la ficha de una de ellas |
| 3:30 - 4:15 | Ranking y **Tu opinión** (analizar una reseña en directo) |
| 4:15 - 5:15 | **Estado**: `/health`, métricas y logs; se ven las peticiones que acabo de hacer |
| 5:15 - 6:15 | Tests y CI (68 tests, workflow de GitHub Actions), Docker y Render: el primer intento que se quedaba sin memoria y cómo lo bajé de 640 a 390 MB |
| 6:15 - 7:00 | Limitaciones y qué mejoraría |

Si algo falla en directo, las capturas de la sección 15 sirven de respaldo.

---

## 17. Limitaciones y posibles mejoras

- **Clase neutra:** el clasificador apenas acierta una de cada cuatro reseñas neutras (recall 0,25). Se podría probar `class_weight="balanced"`, n-gramas o un modelo de embeddings.
- **Pesos a ojo:** los pesos del ranking (70/30, 50/35/15, 60/40) no están optimizados. Me faltaría un conjunto de consultas con respuestas esperadas para medir precisión@k.
- **Perfiles con regex:** detectan expresiones concretas; si alguien escribe "se está muy a gusto trabajando" puede no contarse.
- **Datos históricos:** las reseñas son antiguas y algunas cafeterías habrán cambiado o cerrado.
- **Mock de aspectos por reglas:** con `MODO_IA=mock` el análisis de aspectos es por palabras clave, así que no entiende ironía ni frases complejas. Para eso está el modo real.
- **Ubicaciones:** solo hay 25 cafeterías geocodificadas y pendientes de revisar; todavía no hay mapa.
- **Métricas en memoria:** `/metrics` se reinicia cada vez que se reinicia la API; en producción usaría Prometheus o similar.
- **Club COFI:** SQLite vale para la demo, pero no para varios servidores. La ficha tiene además un registro de demostración que no está conectado al club.
- **Memoria:** después de optimizar la carga y el buscador cabe en Render Free con unos 120 MB de margen (sección 14), pero si el dataset creciera mucho habría que precalcular los perfiles y la matriz TF-IDF y guardarlos en disco.

---

## 18. Datos y licencia

Dataset **TripAdvisor Restaurant Reviews** (versión 2.0.0), de Pablo Pérez-Núñez, Eva Blanco, Verónica Bolón-Canedo y Beatriz Remeseiro, publicado en Zenodo: <https://zenodo.org/records/14622324> (DOI: [10.5281/zenodo.14622324](https://doi.org/10.5281/zenodo.14622324)). Licencia Creative Commons Attribution 4.0 International (CC BY 4.0). Lo descargué el 4 de octubre de 2026.

Las ubicaciones proceden de OpenStreetMap/Nominatim y de Geoapify, y la parte de IA generativa usa la API de NVIDIA. El uso de asistentes de IA durante el desarrollo está explicado en [`AI_USAGE.md`](AI_USAGE.md).
