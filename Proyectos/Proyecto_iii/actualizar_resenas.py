"""Incorpora las reseñas de Club COFI al dataset."""

from pathlib import Path

import pandas as pd

from starter.community_service import CommunityService
from starter.rutas import ruta_dataset


BASE_PATH = ruta_dataset(usar_variable=False, permitir_muestra=False)

OUTPUT_PATH = Path(
    "data/cafeterias_actualizadas.csv"
)


def main():

    original = pd.read_csv(
        BASE_PATH,
        dtype={"itemId": str, "reviewId": str}
    )

    service = CommunityService()

    reviews = service.get_all_reviews()

    cafes = original.drop_duplicates(
        subset=["itemId"]
    ).set_index("itemId")

    new_rows = []

    for review in reviews:

        cafe_id = str(review["cafe_id"])

        if cafe_id not in cafes.index:
            continue

        # Creamos una fila con la estructura original
        row = {
            column: None
            for column in original.columns
        }

        # Recuperamos los datos del establecimiento
        cafe = cafes.loc[cafe_id]

        metadata = [
            "name",
            "city",
            "priceInterval",
            "url_cafeteria",
            "rating_cafeteria",
            "categorias"
        ]

        for column in metadata:

            if column in original.columns:
                row[column] = cafe[column]

        # Añadimos la información de la nueva reseña
        values = {
            "reviewId": f"cofi_{review['id']}",
            "itemId": cafe_id,
            "titulo_review": "Reseña de Club COFI",
            "texto_review": review["text"],
            "rating_review": review["rating"],
            "fecha_review": review["created_at"]
        }

        for column, value in values.items():

            if column in original.columns:
                row[column] = value

        new_rows.append(row)

    updated = pd.concat(
        [
            original,
            pd.DataFrame(
                new_rows,
                columns=original.columns
            )
        ],
        ignore_index=True
    )

    updated = updated.drop_duplicates(
        subset=["reviewId"]
    )

    updated.to_csv(
        OUTPUT_PATH,
        index=False
    )

    print(f"Reseñas originales: {len(original)}")

    print(
        f"Nuevas reseñas incorporadas: "
        f"{len(updated) - len(original)}"
    )

    print(f"Total de reseñas: {len(updated)}")

    print(f"Dataset guardado en: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()