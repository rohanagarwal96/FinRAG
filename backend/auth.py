"""
Keycloak JWT authentication dependency for FastAPI.
Validates RS256 tokens using Keycloak's JWKS endpoint.
"""
import json
import os
import time
from dataclasses import dataclass

import jwt
import requests
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://localhost:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "finrag")
JWKS_URL = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"
ISSUER = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}"

security = HTTPBearer()

# ── JWKS cache ──────────────────────────────────────────────────────────────────
_jwks_cache: dict = {}
_jwks_fetched_at: float = 0.0
_JWKS_TTL = 300  # seconds


def _fetch_jwks() -> dict:
    global _jwks_cache, _jwks_fetched_at
    now = time.monotonic()
    if now - _jwks_fetched_at < _JWKS_TTL and _jwks_cache:
        return _jwks_cache
    try:
        resp = requests.get(JWKS_URL, timeout=5)
        resp.raise_for_status()
        _jwks_cache = resp.json()
        _jwks_fetched_at = now
        return _jwks_cache
    except Exception as exc:
        if _jwks_cache:
            return _jwks_cache  # Serve stale cache if Keycloak is temporarily down
        raise HTTPException(
            status_code=503,
            detail=f"Authentication service unavailable: {exc}",
        )


def _get_public_key(kid: str):
    from jwt.algorithms import RSAAlgorithm

    for attempt in range(2):
        if attempt == 1:
            # Force refresh on second attempt
            global _jwks_fetched_at
            _jwks_fetched_at = 0.0
        jwks = _fetch_jwks()
        for key_data in jwks.get("keys", []):
            if key_data.get("kid") == kid:
                return RSAAlgorithm.from_jwk(json.dumps(key_data))

    raise HTTPException(status_code=401, detail="Token signing key not found")


# ── Token data ──────────────────────────────────────────────────────────────────

@dataclass
class TokenData:
    user_id: str
    username: str
    email: str | None = None


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> TokenData:
    token = credentials.credentials
    try:
        header = jwt.get_unverified_header(token)
    except jwt.exceptions.DecodeError:
        raise HTTPException(status_code=401, detail="Invalid token format")

    kid = header.get("kid")
    if not kid:
        raise HTTPException(status_code=401, detail="Token is missing key ID (kid)")

    public_key = _get_public_key(kid)

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            options={"verify_aud": False},
            issuer=ISSUER,
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidIssuerError:
        raise HTTPException(status_code=401, detail="Token issuer is invalid")
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}")

    user_id: str | None = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token missing subject (sub)")

    username: str = payload.get("preferred_username") or payload.get("email") or user_id
    email: str | None = payload.get("email")

    return TokenData(user_id=user_id, username=username, email=email)
