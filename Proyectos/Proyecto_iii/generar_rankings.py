"""Generación offline de los rankings de COFI."""

import os


# Los rankings se generan utilizando NVIDIA real
os.environ["MODO_IA"] = "real"

from starter.ranking_service import RankingService


def main():

    print("Iniciando generación de rankings COFI")

    service = RankingService()

    rankings = service.generate_all(
        top_n=10
    )

    service.save_rankings(rankings)

    print("Rankings generados correctamente")


if __name__ == "__main__":
    main()