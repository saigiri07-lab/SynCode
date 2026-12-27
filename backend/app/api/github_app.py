
import httpx

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from app.config import settings
from app.database.db import get_db
from app.models import GitHubConnection, User
from app.security.authentication import get_current_user
from app.security.github_app import generate_github_app_jwt
from app.security.github_installation import get_installation_details


router = APIRouter(
    prefix="/github-app",
    tags=["GitHub App"],
)


GITHUB_API_URL = "https://api.github.com"
GITHUB_API_VERSION = "2026-03-10"


state_serializer = URLSafeTimedSerializer(
    settings.SECRET_KEY,
    salt="github-app-installation",
)


def get_github_app_headers():
    app_jwt = generate_github_app_jwt()

    if not isinstance(app_jwt, str) or not app_jwt.strip():
        raise RuntimeError("Unable to generate GitHub App authentication")

    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {app_jwt}",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
        "User-Agent": "SynCode",
    }


@router.get("/install")
def initiate_github_installation(
    current_user: User = Depends(get_current_user),
):
    state = state_serializer.dumps({
        "user_id": current_user.id,
    })

    installation_url = (
        f"https://github.com/apps/"
        f"{settings.GITHUB_APP_SLUG}/installations/new"
        f"?state={state}"
    )

    return {
        "installation_url": installation_url,
    }


@router.get("/status")
def get_github_installation_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    connections = (
        db.query(GitHubConnection)
        .filter(GitHubConnection.user_id == current_user.id)
        .order_by(GitHubConnection.connected_at.desc())
        .all()
    )

    installations = [
        {
            "installation_id": connection.installation_id,
            "account_id": connection.account_id,
            "account_login": connection.account_login,
            "account_type": connection.account_type,
            "repository_selection": connection.repository_selection,
            "connected_at": connection.connected_at,
        }
        for connection in connections
    ]

    return {
        "connected": len(installations) > 0,
        "installations": installations,
    }


@router.delete("/installations/{installation_id}")
def delete_github_installation(
    installation_id: int = Path(..., gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    connection = (
        db.query(GitHubConnection)
        .filter(
            GitHubConnection.installation_id == installation_id,
            GitHubConnection.user_id == current_user.id,
        )
        .first()
    )

    if connection is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="GitHub installation not found for this user",
        )

    url = (
        f"{GITHUB_API_URL}/app/installations/"
        f"{installation_id}"
    )

    try:
        response = httpx.delete(
            url,
            headers=get_github_app_headers(),
            timeout=20.0,
        )

    except (httpx.RequestError, RuntimeError, FileNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to contact GitHub to remove the installation",
        )

    # GitHub returns 204 when the installation is successfully removed.
    # A 404 means it is already absent, so the stale local record can
    # safely be removed too.
    if response.status_code not in {204, 404}:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "GitHub could not remove the installation "
                f"(HTTP {response.status_code})"
            ),
        )

    account_login = connection.account_login

    try:
        db.delete(connection)
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "GitHub installation was removed, but SynCode could not "
                "update its saved connection. Refresh the connection status."
            ),
        )

    return {
        "message": "GitHub installation removed successfully",
        "installation_id": installation_id,
        "account_login": account_login,
    }


@router.get("/callback")
def github_installation_callback(
    installation_id: int = Query(..., gt=0),
    setup_action: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
):
    if setup_action not in {"install", "update"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported GitHub installation action",
        )

    try:
        state_data = state_serializer.loads(
            state,
            max_age=600,
        )

    except SignatureExpired:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub installation state has expired",
        )

    except BadSignature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid GitHub installation state",
        )
    if not isinstance(state_data, dict):
      raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid GitHub installation state",
    )

    user_id = state_data.get("user_id")

    if not isinstance(user_id, int) or isinstance(user_id, bool):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user information in installation state",
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active.is_(True),
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="SynCode user not found or inactive",
        )

    try:
        installation = get_installation_details(
            installation_id=installation_id,
        )

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid GitHub installation ID",
        )

    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to verify GitHub installation",
        )

    existing_connection = db.query(GitHubConnection).filter(
        GitHubConnection.installation_id == installation_id
    ).first()

    if existing_connection is not None:
        if existing_connection.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "This GitHub installation is already connected "
                    "to another SynCode user"
                ),
            )

        existing_connection.account_id = installation["account_id"]
        existing_connection.account_login = installation["account_login"]
        existing_connection.account_type = installation["account_type"]
        existing_connection.repository_selection = installation[
            "repository_selection"
        ]

    else:
        connection = GitHubConnection(
            user_id=user.id,
            installation_id=installation["installation_id"],
            account_id=installation["account_id"],
            account_login=installation["account_login"],
            account_type=installation["account_type"],
            repository_selection=installation["repository_selection"],
        )

        db.add(connection)

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save GitHub installation",
        )

    return {
        "message": "GitHub App installation connected successfully",
        "account_login": installation["account_login"],
        "account_type": installation["account_type"],
        "repository_selection": installation["repository_selection"],
    }
