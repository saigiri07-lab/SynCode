
import time
from pathlib import Path

import jwt

from app.config import settings


def generate_github_app_jwt() -> str:
    app_id = settings.GITHUB_APP_ID
    private_key_path = settings.GITHUB_APP_PRIVATE_KEY_PATH

    if app_id is None:
        raise RuntimeError("GitHub App ID is not configured")

    if not private_key_path:
        raise RuntimeError("GitHub private key path is not configured")

    key_path = Path(private_key_path)

    if not key_path.is_absolute():
        key_path = Path(__file__).resolve().parents[2] / key_path

    if not key_path.is_file():
        raise FileNotFoundError("GitHub App private key not found")

    private_key = key_path.read_text(encoding="utf-8")

    now = int(time.time())

    payload = {
        "iat": now - 60,
        "exp": now + (9 * 60),
        "iss": str(app_id),
    }

    try:
        return jwt.encode(
            payload,
            private_key,
            algorithm="RS256",
        )

    except (jwt.PyJWTError, ValueError) as exc:
        raise RuntimeError(
            "Unable to generate GitHub App JWT"
        ) from exc
