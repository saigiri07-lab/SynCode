
import logging
from urllib.parse import urlencode

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.config import settings
from app.database.db import get_db
from app.models import User
from app.schemas import (
    UserRegister,
    UserResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.security.password import hash_password, verify_password
from app.security.token import create_access_token
from app.security.authentication import get_current_user
from app.security.password_reset import (
    create_password_reset_token,
    get_password_reset_user_id,
    verify_password_reset_token,
)
from app.security.password_reset_email import send_password_reset_email


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db),
):
    existing_email = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    existing_username = db.query(User).filter(
        User.username == user_data.username
    ).first()

    if existing_username:
        raise HTTPException(
            status_code=409,
            detail="Username already taken",
        )

    new_user = User(
        username=user_data.username,
        email=str(user_data.email),
        hashed_password=hash_password(user_data.password),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.post("/login")
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.email == form_data.username
    ).first()

    if not user or not verify_password(
        form_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is inactive",
        )

    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
def get_user_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user


@router.post("/forgot-password")
def forgot_password(
    request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    generic_response = {
        "message": (
            "If an active account exists for this email, "
            "a password-reset link will be sent."
        )
    }

    user = db.query(User).filter(
        User.email == str(request.email)
    ).first()

    if not user or not user.is_active:
        return generic_response

    reset_token = create_password_reset_token(
        user_id=user.id,
        hashed_password=user.hashed_password,
    )

    query_string = urlencode({"token": reset_token})

    reset_url = (
        f"{settings.FRONTEND_URL.rstrip('/')}"
        f"/reset-password?{query_string}"
    )

    background_tasks.add_task(
        _send_reset_email_safely,
        user.email,
        reset_url,
    )

    return generic_response


def _send_reset_email_safely(
    email: str,
    reset_url: str,
) -> None:
    try:
        send_password_reset_email(
            to_email=email,
            reset_url=reset_url,
        )
    except Exception:
        logger.exception(
            "Unable to deliver a password-reset email."
        )


@router.post("/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    user_id = get_password_reset_user_id(request.token)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password-reset link.",
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password-reset link.",
        )

    is_valid = verify_password_reset_token(
        token=request.token,
        user_id=user.id,
        hashed_password=user.hashed_password,
    )

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password-reset link.",
        )

    user.hashed_password = hash_password(
        request.new_password
    )

    db.commit()

    return {
        "message": "Your password has been reset successfully."
    }
