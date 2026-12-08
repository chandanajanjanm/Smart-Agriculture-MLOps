import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from typing import Any

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator

from ...database import database_connection

router = APIRouter(prefix="/api/auth", tags=["authentication"])
SESSION_COOKIE = "terra_session"
SESSION_DURATION_SECONDS = 60 * 60 * 24 * 7
PASSWORD_ITERATIONS = 310_000
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    farm_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name", "farm_name")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


def _password_hash(password: str, salt: bytes | None = None) -> str:
    actual_salt = salt or secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), actual_salt, PASSWORD_ITERATIONS
    )
    return f"{actual_salt.hex()}:{derived.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    salt_hex, _, _ = stored_hash.partition(":")
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    return hmac.compare_digest(_password_hash(password, salt), stored_hash)


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _set_session(response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + SESSION_DURATION_SECONDS
    with database_connection() as connection:
        connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (int(time.time()),))
        connection.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (_token_digest(token), user_id, expires_at),
        )
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=SESSION_DURATION_SECONDS,
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        samesite="lax",
        path="/",
    )


def _user_payload(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "email": row["email"],
        "full_name": row["full_name"],
        "farm_name": row["farm_name"],
    }


def require_user(terra_session: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict[str, Any]:
    if not terra_session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in.")

    with database_connection() as connection:
        row = connection.execute(
            """
            SELECT users.id, users.email, users.full_name, users.farm_name
            FROM sessions JOIN users ON users.id = sessions.user_id
            WHERE sessions.token_hash = ? AND sessions.expires_at > ?
            """,
            (_token_digest(terra_session), int(time.time())),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your session expired. Please sign in again.")
    return _user_payload(row)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, response: Response) -> dict[str, Any]:
    try:
        with database_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO users (email, full_name, farm_name, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (request.email, request.full_name, request.farm_name, _password_hash(request.password)),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from error

    _set_session(response, user_id)
    return {
        "id": user_id,
        "email": request.email,
        "full_name": request.full_name,
        "farm_name": request.farm_name,
    }


@router.post("/login")
def login(request: LoginRequest, response: Response) -> dict[str, Any]:
    with database_connection() as connection:
        row = connection.execute(
            "SELECT * FROM users WHERE email = ?", (request.email,)
        ).fetchone()
    if row is None or not _verify_password(request.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is incorrect.")

    _set_session(response, row["id"])
    return _user_payload(row)


@router.get("/me")
def get_current_user(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    terra_session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> Response:
    if terra_session:
        with database_connection() as connection:
            connection.execute(
                "DELETE FROM sessions WHERE token_hash = ?", (_token_digest(terra_session),)
            )
    response.delete_cookie(key=SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
