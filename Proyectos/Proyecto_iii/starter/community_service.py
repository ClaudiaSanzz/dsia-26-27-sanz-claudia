"""Servicio de comunidad y puntos de COFI."""

import os
import sqlite3
import secrets
import hashlib

from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "cofi.db"
)

POINTS_PER_REVIEW = 50


def get_level(points):

    if points < 200:
        return "Coffee Lover"

    if points < 500:
        return "Coffee Explorer"

    if points <= 1000:
        return "Coffee Master"

    return "Coffee Legend"


class CommunityService:

    def __init__(self, path=None):

        self.path = Path(
            path or os.getenv("COFI_DB_PATH", str(DB_PATH))
        )

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.create_tables()

    @contextmanager
    def connect(self):

        connection = sqlite3.connect(
            self.path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row

        connection.execute("PRAGMA foreign_keys = ON")

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def create_tables(self):

        with self.connect() as connection:

            connection.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    points INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    cafe_id TEXT NOT NULL,
                    cafe_name TEXT NOT NULL,
                    rating INTEGER NOT NULL
                        CHECK (rating BETWEEN 1 AND 5),
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE (user_id, cafe_id),
                    FOREIGN KEY (user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    expires_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                );
            """)

    def register(self, name, email, password):

        name = name.strip()
        email = email.strip().lower()

        if not name or len(name) > 80:
            raise ValueError("Introduce un nombre válido")

        if "@" not in email or len(email) > 254:
            raise ValueError("Introduce un correo válido")

        if len(password) < 8 or len(password) > 128:
            raise ValueError(
                "La contraseña debe tener entre 8 y 128 caracteres"
            )

        try:
            with self.connect() as connection:

                connection.execute("""
                    INSERT INTO users
                    (name, email, password_hash)
                    VALUES (?, ?, ?)
                """, (
                    name,
                    email,
                    generate_password_hash(password)
                ))

        except sqlite3.IntegrityError:
            raise ValueError(
                "Este correo ya está registrado"
            )

        return self.login(email, password)

    def login(self, email, password):

        with self.connect() as connection:

            user = connection.execute("""
                SELECT * FROM users
                WHERE email = ?
            """, (
                email.strip().lower(),
            )).fetchone()

            if not user or not check_password_hash(
                user["password_hash"], password
            ):
                raise ValueError(
                    "Correo o contraseña incorrectos"
                )

            token = secrets.token_urlsafe(32)

            token_hash = hashlib.sha256(
                token.encode()
            ).hexdigest()

            expires_at = (
                datetime.now(timezone.utc)
                + timedelta(days=1)
            ).isoformat()

            connection.execute("""
                INSERT INTO sessions
                (token_hash, user_id, expires_at)
                VALUES (?, ?, ?)
            """, (
                token_hash,
                user["id"],
                expires_at
            ))

        return {"token": token}

    def authenticate(self, token):

        if not token:
            raise PermissionError("Inicia sesión")

        token_hash = hashlib.sha256(
            token.encode()
        ).hexdigest()

        now = datetime.now(timezone.utc).isoformat()

        with self.connect() as connection:

            session = connection.execute("""
                SELECT user_id FROM sessions
                WHERE token_hash = ?
                AND expires_at > ?
            """, (
                token_hash,
                now
            )).fetchone()

        if not session:
            raise PermissionError(
                "Tu sesión ha caducado"
            )

        return session["user_id"]

    def logout(self, token):

        token_hash = hashlib.sha256(
            token.encode()
        ).hexdigest()

        with self.connect() as connection:

            connection.execute("""
                DELETE FROM sessions
                WHERE token_hash = ?
            """, (token_hash,))

    def get_profile(self, user_id):

        with self.connect() as connection:

            user = connection.execute("""
                SELECT id, name, email, points
                FROM users
                WHERE id = ?
            """, (user_id,)).fetchone()

            reviews = connection.execute("""
                SELECT cafe_name, rating, text, created_at
                FROM reviews
                WHERE user_id = ?
                ORDER BY id DESC
            """, (user_id,)).fetchall()

        if not user:
            raise ValueError("Usuario no encontrado")

        profile = dict(user)

        profile["level"] = get_level(
            profile["points"]
        )

        profile["reviews"] = [
            dict(review) for review in reviews
        ]

        profile["total_reviews"] = len(reviews)

        return profile

    def add_review(
        self,
        user_id,
        cafe_id,
        cafe_name,
        rating,
        text
    ):

        text = text.strip()

        if not cafe_id or not cafe_name:
            raise ValueError(
                "Selecciona una cafetería"
            )

        if rating not in [1, 2, 3, 4, 5]:
            raise ValueError(
                "Selecciona una valoración válida"
            )

        if len(text) < 20 or len(text) > 3000:
            raise ValueError(
                "La reseña debe tener entre 20 y 3000 caracteres"
            )

        try:
            with self.connect() as connection:

                connection.execute("""
                    INSERT INTO reviews
                    (
                        user_id, cafe_id, cafe_name,
                        rating, text, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    str(cafe_id),
                    cafe_name,
                    rating,
                    text,
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                ))

                # Sumamos los puntos en la misma transacción
                connection.execute("""
                    UPDATE users
                    SET points = points + ?
                    WHERE id = ?
                """, (
                    POINTS_PER_REVIEW,
                    user_id
                ))

        except sqlite3.IntegrityError:
            raise ValueError(
                "Ya has publicado una reseña de esta cafetería"
            )

        return {
            "message": "Reseña publicada correctamente",
            "earned_points": POINTS_PER_REVIEW,
            "profile": self.get_profile(user_id)
        }

    def get_all_reviews(self):

        with self.connect() as connection:

            reviews = connection.execute("""
                SELECT * FROM reviews
                ORDER BY id
            """).fetchall()

        return [
            dict(review) for review in reviews
        ]