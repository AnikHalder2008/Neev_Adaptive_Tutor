"""Authentication utilities: PBKDF2 password hashing and bearer token resolution."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Any, Dict, Optional

from fastapi import Header, HTTPException

from app.db import (
    create_session,
    delete_session,
    get_user_by_email,
    get_user_by_token,
)

PBKDF2_ITERATIONS = 120_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected = stored_hash.split("$", 1)
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return hmac.compare_digest(digest, expected)


def issue_session_token(user_id: int) -> Dict[str, Any]:
    token = secrets.token_urlsafe(32)
    return create_session(user_id, token)


def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    user = get_user_by_email(email)
    if not user or not verify_password(password, user["password_hash"]):
        return None
    safe_user = dict(user)
    safe_user.pop("password_hash", None)
    return safe_user


def logout_token(token: str) -> None:
    delete_session(token)


def extract_bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def resolve_optional_user(
    authorization: Optional[str] = Header(default=None),
) -> Optional[Dict[str, Any]]:
    token = extract_bearer_token(authorization)
    if not token:
        return None
    return get_user_by_token(token)


def require_authenticated_user(
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    token = extract_bearer_token(authorization)
    user = get_user_by_token(token) if token else None
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")
    return user
