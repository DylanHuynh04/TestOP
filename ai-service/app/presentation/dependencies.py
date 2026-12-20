from __future__ import annotations

import hmac

from fastapi import Depends, Header, HTTPException, status

from app.infrastructure.config import Settings, get_settings


def verify_service_token(
    x_service_token: str | None = Header(default=None, alias="X-Service-Token"),
    settings: Settings = Depends(get_settings),
) -> None:
    expected = settings.internal_service_token
    if not expected:
        return
    if not x_service_token or not hmac.compare_digest(x_service_token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "UNAUTHORIZED_SERVICE",
                    "message": "Invalid or missing X-Service-Token header.",
                }
            },
        )

