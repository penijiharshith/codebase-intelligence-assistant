import hmac
import os

from fastapi import Header, HTTPException, status


API_KEY_ENV_VAR = "CODEBASE_API_KEY"
API_KEY_HEADER = "X-API-Key"


def require_api_key(
    x_api_key: str | None = Header(default=None, alias=API_KEY_HEADER),
) -> None:
    """Require a configured API key for protected API routes."""
    expected_api_key = os.getenv(API_KEY_ENV_VAR, "").strip()
    provided_api_key = x_api_key or ""

    if not expected_api_key or not hmac.compare_digest(
        provided_api_key,
        expected_api_key,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )
