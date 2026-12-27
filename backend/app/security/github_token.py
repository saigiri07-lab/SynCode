
from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


def get_fernet() -> Fernet:
    key = settings.GITHUB_TOKEN_ENCRYPTION_KEY

    if not key:
        raise RuntimeError(
            "GitHub token encryption key is not configured"
        )

    try:
        return Fernet(key.encode("utf-8"))

    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "Invalid GitHub token encryption key"
        ) from exc


def encrypt_github_token(token: str) -> str:
    if not isinstance(token, str) or not token.strip():
        raise ValueError("GitHub token cannot be empty")

    fernet = get_fernet()

    encrypted_token = fernet.encrypt(
        token.encode("utf-8")
    )

    return encrypted_token.decode("utf-8")


def decrypt_github_token(encrypted_token: str) -> str:
    if not isinstance(encrypted_token, str) or not encrypted_token:
        raise ValueError("Encrypted GitHub token cannot be empty")

    fernet = get_fernet()

    try:
        decrypted_token = fernet.decrypt(
            encrypted_token.encode("utf-8")
        )

        return decrypted_token.decode("utf-8")

    except InvalidToken as exc:
        raise ValueError(
            "GitHub token could not be decrypted"
        ) from exc
