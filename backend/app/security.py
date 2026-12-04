"""Shared API key verification for write endpoints (POST/PUT/DELETE)."""
from fastapi import Header, HTTPException, status
from .config import settings


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> str:
    if not settings.api_key:
        return ""
    if x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Invalid or missing X-API-Key header.", "fields": []},
        )
    return x_api_key
