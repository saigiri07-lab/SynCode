
import logging
import smtplib
import ssl
from email.message import EmailMessage
from html import escape

from app.config import settings

logger = logging.getLogger(__name__)


def send_password_reset_email(to_email: str, reset_url: str) -> None:
    """
    Send a password-reset email using the configured SMTP server.

    Raises RuntimeError if the SMTP configuration is incomplete.
    Raises SMTP-related exceptions if delivery fails.
    """

    required_settings = {
        "SMTP_HOST": settings.SMTP_HOST,
        "SMTP_FROM_EMAIL": settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME,
        "SMTP_USERNAME": settings.SMTP_USERNAME,
        "SMTP_PASSWORD": settings.SMTP_PASSWORD,
    }

    missing_settings = [
        name for name, value in required_settings.items() if not value
    ]

    if missing_settings:
        raise RuntimeError(
            "Password-reset email configuration is incomplete. "
            f"Missing settings: {', '.join(missing_settings)}"
        )

    sender_email = settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME

    expiry_minutes = settings.PASSWORD_RESET_TOKEN_EXPIRE_SECONDS // 60

    message = EmailMessage()
    message["Subject"] = "Reset your SynCode password"
    message["From"] = sender_email
    message["To"] = to_email

    message.set_content(
        f"""
Hello,

We received a request to reset the password for your SynCode account.

Use the following link to reset your password:

{reset_url}

This link expires in {expiry_minutes} minutes.

If you did not request a password reset, you can safely ignore this email.

SynCode Team
"""
    )

    safe_reset_url = escape(reset_url, quote=True)

    message.add_alternative(
        f"""
        <html>
            <body>
                <h2>Password Reset Request</h2>
                <p>
                    We received a request to reset the password
                    for your SynCode account.
                </p>
                <p>
                    Click the button below to choose a new password:
                </p>
                <p>
                    <a href="{safe_reset_url}"
                       style="
                           display: inline-block;
                           padding: 12px 20px;
                           background-color: #38bdf8;
                           color: white;
                           text-decoration: none;
                           border-radius: 8px;
                       ">
                        Reset Password
                    </a>
                </p>
                <p>
                    This link expires in {expiry_minutes} minutes.
                </p>
                <p>
                    If you did not request a password reset,
                    you can safely ignore this email.
                </p>
                <p>SynCode Team</p>
            </body>
        </html>
        """,
        subtype="html",
    )

    context = ssl.create_default_context()

    with smtplib.SMTP(
        settings.SMTP_HOST,
        settings.SMTP_PORT,
        timeout=15,
    ) as server:

        if settings.SMTP_USE_TLS:
            server.starttls(context=context)

        server.login(
            settings.SMTP_USERNAME,
            settings.SMTP_PASSWORD,
        )

        server.send_message(message)

    logger.info("Password-reset email sent successfully.")
