"""Endpoints de Club COFI."""


from functools import lru_cache

import pandas as pd

from flask import Blueprint, jsonify, request

from starter.community_service import CommunityService
from starter.rutas import ruta_dataset


community_blueprint = Blueprint(
    "community",
    __name__
)


@lru_cache(maxsize=1)
def get_service():

    return CommunityService()


@lru_cache(maxsize=1)
def get_catalog():

    path = ruta_dataset()

    cafes = pd.read_csv(
        path,
        usecols=["itemId", "name"],
        dtype={"itemId": str}
    )

    cafes = cafes.dropna()

    cafes = cafes.drop_duplicates(
        subset=["itemId"]
    )

    return dict(
        zip(cafes["itemId"], cafes["name"])
    )


def get_token():

    authorization = request.headers.get(
        "Authorization", ""
    )

    if authorization.startswith("Bearer "):
        return authorization[7:]

    return ""


def get_user_id():

    return get_service().authenticate(
        get_token()
    )


@community_blueprint.post("/community/register")
def register():

    data = request.get_json(silent=True) or {}

    try:

        result = get_service().register(
            data.get("name", ""),
            data.get("email", ""),
            data.get("password", "")
        )

        return jsonify(result), 201

    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@community_blueprint.post("/community/login")
def login():

    data = request.get_json(silent=True) or {}

    try:

        result = get_service().login(
            data.get("email", ""),
            data.get("password", "")
        )

        return jsonify(result)

    except ValueError as error:
        return jsonify({"error": str(error)}), 401


@community_blueprint.post("/community/logout")
def logout():

    get_service().logout(get_token())

    return jsonify({"status": "ok"})


@community_blueprint.get("/community/profile")
def profile():

    try:

        user_id = get_user_id()

        return jsonify(
            get_service().get_profile(user_id)
        )

    except PermissionError as error:
        return jsonify({"error": str(error)}), 401


@community_blueprint.get("/community/cafes")
def cafes():

    catalog = get_catalog()

    results = [
        {"itemId": item_id, "name": name}
        for item_id, name in catalog.items()
    ]

    results.sort(
        key=lambda cafe: cafe["name"].lower()
    )

    return jsonify(results)


@community_blueprint.post("/community/reviews")
def review():

    data = request.get_json(silent=True) or {}

    try:

        user_id = get_user_id()

        cafe_id = str(data.get("cafe_id", ""))

        catalog = get_catalog()

        if cafe_id not in catalog:
            raise ValueError("Cafetería no encontrada")

        rating = data.get("rating")

        if type(rating) is not int:
            raise ValueError("Valoración no válida")

        result = get_service().add_review(
            user_id,
            cafe_id,
            catalog[cafe_id],
            rating,
            data.get("text", "")
        )

        return jsonify(result), 201

    except PermissionError as error:
        return jsonify({"error": str(error)}), 401

    except ValueError as error:
        return jsonify({"error": str(error)}), 400