"""
Public registration endpoint — creates a new Keycloak user via the Admin REST API.
No auth token required (caller is not yet logged in).
"""
import os
import re

import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

router = APIRouter()

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://localhost:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "finrag")
KC_ADMIN_USER = os.getenv("KEYCLOAK_ADMIN_USER", "admin")
KC_ADMIN_PASSWORD = os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin123")


class RegisterRequest(BaseModel):
    username: str
    email: str
    first_name: str
    last_name: str
    password: str

    @field_validator("username")
    @classmethod
    def username_valid(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        if not all(c.isalnum() or c in "_-." for c in v):
            raise ValueError("Username may only contain letters, numbers, _, -, .")
        return v

    @field_validator("email")
    @classmethod
    def email_valid(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("Invalid email address")
        return v

    @field_validator("password")
    @classmethod
    def password_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        return v


def _admin_token() -> str:
    """Obtain a short-lived admin token from the master realm."""
    try:
        resp = requests.post(
            f"{KEYCLOAK_URL}/realms/master/protocol/openid-connect/token",
            data={
                "client_id": "admin-cli",
                "username": KC_ADMIN_USER,
                "password": KC_ADMIN_PASSWORD,
                "grant_type": "password",
            },
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()["access_token"]
    except Exception as exc:
        raise HTTPException(503, f"Authentication service unavailable: {exc}")


@router.post("/auth/register", status_code=201)
def register(body: RegisterRequest):
    token = _admin_token()

    payload = {
        "username": body.username,
        "email": body.email,
        "firstName": body.first_name,
        "lastName": body.last_name,
        "enabled": True,
        "emailVerified": True,
        "credentials": [
            {"type": "password", "value": body.password, "temporary": False}
        ],
        "realmRoles": ["user"],
    }

    resp = requests.post(
        f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}/users",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )

    if resp.status_code == 409:
        raise HTTPException(409, "Username or email is already taken")
    if not resp.ok:
        raise HTTPException(500, "Failed to create account. Please try again.")

    return {"detail": "Account created successfully"}
