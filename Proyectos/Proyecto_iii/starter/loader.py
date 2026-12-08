from pathlib import Path

import pandas as pd


class CafeLoader:

    def load_csv(self, path, columns=None, category_columns=None):
        """Carga el CSV de reseñas.

        columns: si se indica, solo se leen esas columnas. Las que no estén
        en el fichero se ignoran (los CSV pequeños de los tests no las
        tienen todas), así que no da error.
        category_columns: columnas con muchos valores repetidos (nombre,
        ciudad, categorías...) que se guardan como "category" para ocupar
        menos memoria.
        """
        # Comprobamos que existe el archivo
        if not Path(path).exists():
            raise FileNotFoundError(f"No existe el archivo: {path}")

        # Cargamos los datos
        if columns is None:
            datos = pd.read_csv(path)
        else:
            columnas = set(columns)
            datos = pd.read_csv(path, usecols=lambda c: c in columnas)

        for columna in category_columns or []:
            if columna in datos.columns:
                datos[columna] = datos[columna].astype("category")

        return datos
