
import hashlib
import hmac

from itsdangerous import (
    BadSignature,
    SignatureExpired,
    URLSafeTimedSerializer,
)

from app.config import settings

RESET_TOKEN_SALT = "syncode-password-reset"


def _get_serializer():
    return URLSafeTimedSerializer(
        secret_key=settings.SECRET_KEY,
        salt=RESET_TOKEN_SALT,
    )


def _get_password_fingerprint(hashed_password: str) -> str:
    return hashlib.sha256(
        hashed_password.encode("utf-8")
    ).hexdigest()


def create_password_reset_token(
    user_id: int,
    hashed_password: str,
) -> str:
    if user_id <= 0:
        raise ValueError("Invalid user ID")

    if not hashed_password:
        raise ValueError("Password hash cannot be empty")

    payload = {
        "purpose": "password-reset",
        "sub": str(user_id),
        "password_fingerprint": _get_password_fingerprint(
            hashed_password
        ),
    }

    return _get_serializer().dumps(payload)


def get_password_reset_user_id(token: str) -> int | None:
    if not token:
        return None

    try:
        payload = _get_serializer().loads(
            token,
            max_age=settings.PASSWORD_RESET_TOKEN_EXPIRE_SECONDS,
        )
    except (BadSignature, SignatureExpired):
        return None

    if not isinstance(payload, dict):
        return None

    if payload.get("purpose") != "password-reset":
        return None

    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        return None

    if user_id <= 0:
        return None

    return user_id


def verify_password_reset_token(
    token: str,
    user_id: int,
    hashed_password: str,
) -> bool:
    if not token or user_id <= 0 or not hashed_password:
        return False

    try:
        payload = _get_serializer().loads(
            token,
            max_age=settings.PASSWORD_RESET_TOKEN_EXPIRE_SECONDS,
        )
    except (BadSignature, SignatureExpired):
        return False

    if not isinstance(payload, dict):
        return False

    if payload.get("purpose") != "password-reset":
        return False

    if payload.get("sub") != str(user_id):
        return False

    expected_fingerprint = _get_password_fingerprint(
        hashed_password
    )

    actual_fingerprint = payload.get("password_fingerprint")

    if not isinstance(actual_fingerprint, str):
        return False

    return hmac.compare_digest(
        actual_fingerprint,
        expected_fingerprint,
    )
