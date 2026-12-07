"""Rutas comunes del proyecto.

El dataset completo pesa unos 70 MB en CSV y GitHub no deja subir
ficheros de más de 50 MB sin avisos (y bloquea a partir de 100 MB),
así que en el repositorio va comprimido como ``cafeterias_limpias.csv.gz``
(unos 21 MB). pandas lee el ``.gz`` directamente, así que el resto del
código no tiene que saber si el fichero está comprimido o no.

Orden de búsqueda:
1. La variable de entorno ``CAFES_DATA_PATH`` (si apunta a algo que existe).
2. ``data/cafeterias_limpias.csv`` (por si alguien lo tiene descomprimido).
3. ``data/cafeterias_limpias.csv.gz`` (lo que va en el repo).
4. ``data/cafeterias_muestra.csv`` (muestra pequeña para tests y demos).
"""

import os
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data"

DATASET_CSV = DATOS / "cafeterias_limpias.csv"
DATASET_GZ = DATOS / "cafeterias_limpias.csv.gz"
MUESTRA = DATOS / "cafeterias_muestra.csv"


def _resolver(ruta):
    """Acepta rutas absolutas o relativas (al cwd o a la raíz del repo)."""

    ruta = Path(ruta)

    return ruta if ruta.exists() else None


def ruta_dataset(usar_variable=True, permitir_muestra=True):
    """Devuelve la ruta del dataset de reseñas que hay que usar."""

    candidatos = []

    if usar_variable and os.getenv("CAFES_DATA_PATH"):
        variable = Path(os.getenv("CAFES_DATA_PATH"))
        candidatos += [variable, RAIZ / variable]

    # Primero miramos en data/ respecto al directorio actual (así se puede
    # ejecutar con otra carpeta de datos, como hacen los tests) y después
    # en la carpeta data/ del propio repositorio.
    candidatos += [
        Path("data") / DATASET_CSV.name,
        Path("data") / DATASET_GZ.name,
        DATASET_CSV,
        DATASET_GZ,
    ]

    if permitir_muestra:
        candidatos += [Path("data") / MUESTRA.name, MUESTRA]

    for candidato in candidatos:
        ruta = _resolver(candidato)
        if ruta is not None:
            return ruta

    raise FileNotFoundError(
        "No encuentro ningún dataset en data/ "
        "(cafeterias_limpias.csv[.gz] o cafeterias_muestra.csv)"
    )


def hay_dataset_completo():
    return DATASET_CSV.exists() or DATASET_GZ.exists()
