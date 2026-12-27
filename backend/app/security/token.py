from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


def create_access_token(data: dict) -> str:
    if not isinstance(data, dict):
        raise ValueError("Token data must be a dictionary")

    if not data:
        raise ValueError("Token data cannot be empty")

    expiry_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES

    if (
        isinstance(expiry_minutes, bool)
        or not isinstance(expiry_minutes, int)
        or expiry_minutes <= 0
    ):
        raise ValueError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer"
        )

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expiry_minutes
    )

    to_encode.update({
        "exp": expire,
    })

    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    return encoded_jwt