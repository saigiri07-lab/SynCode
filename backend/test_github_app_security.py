
import pytest

from app.models import GitHubConnection
import app.api.github_app as github_app_api

from test_github_publishing import publishing_setup


def make_state(user_id):
    return github_app_api.state_serializer.dumps({
        "user_id": user_id,
    })


def mock_installation_details(monkeypatch, installation_id=555555):
    monkeypatch.setattr(
        github_app_api,
        "get_installation_details",
        lambda installation_id: {
            "installation_id": installation_id,
            "account_id": 987654,
            "account_login": "new-test-owner",
            "account_type": "Organization",
            "repository_selection": "all",
        },
    )


def callback(client, installation_id, user_id, **overrides):
    params = {
        "installation_id": installation_id,
        "setup_action": "install",
        "state": make_state(user_id),
    }
    params.update(overrides)

    return client.get(
        "/github-app/callback",
        params=params,
    )


def test_successful_installation_callback(
    publishing_setup,
    monkeypatch,
):
    mock_installation_details(monkeypatch)

    response = callback(
        publishing_setup["client"],
        555555,
        publishing_setup["user1"].id,
    )

    assert response.status_code == 200
    assert response.json()["account_login"] == "new-test-owner"

    connection = (
        publishing_setup["db"]
        .query(GitHubConnection)
        .filter(GitHubConnection.installation_id == 555555)
        .first()
    )

    assert connection is not None
    assert connection.user_id == publishing_setup["user1"].id
    assert connection.account_type == "Organization"


def test_repeated_callback_updates_existing_connection(
    publishing_setup,
    monkeypatch,
):
    connection = publishing_setup["connection"]

    monkeypatch.setattr(
        github_app_api,
        "get_installation_details",
        lambda installation_id: {
            "installation_id": installation_id,
            "account_id": 111222,
            "account_login": "renamed-owner",
            "account_type": "Organization",
            "repository_selection": "selected",
        },
    )

    response = callback(
        publishing_setup["client"],
        connection.installation_id,
        publishing_setup["user1"].id,
    )

    assert response.status_code == 200

    db = publishing_setup["db"]

    matching_connections = (
        db.query(GitHubConnection)
        .filter(
            GitHubConnection.installation_id == connection.installation_id
        )
        .all()
    )

    assert len(matching_connections) == 1
    assert matching_connections[0].account_login == "renamed-owner"
    assert matching_connections[0].repository_selection == "selected"


def test_prevent_installation_owned_by_another_user(
    publishing_setup,
    monkeypatch,
):
    connection = publishing_setup["connection"]

    publishing_setup["current_user"]["user"] = (
        publishing_setup["user2"]
    )

    mock_installation_details(
        monkeypatch,
        connection.installation_id,
    )

    response = callback(
        publishing_setup["client"],
        connection.installation_id,
        publishing_setup["user2"].id,
    )

    assert response.status_code == 409


def test_reject_unsupported_setup_action(publishing_setup):
    response = callback(
        publishing_setup["client"],
        555555,
        publishing_setup["user1"].id,
        setup_action="delete",
    )

    assert response.status_code == 400


def test_reject_invalid_signed_state(publishing_setup):
    response = publishing_setup["client"].get(
        "/github-app/callback",
        params={
            "installation_id": 555555,
            "setup_action": "install",
            "state": "invalid-state",
        },
    )

    assert response.status_code == 400


def test_reject_expired_signed_state(
    publishing_setup,
    monkeypatch,
):
    monkeypatch.setattr(
        github_app_api.state_serializer,
        "loads",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            github_app_api.SignatureExpired("expired")
        ),
    )

    response = publishing_setup["client"].get(
        "/github-app/callback",
        params={
            "installation_id": 555555,
            "setup_action": "install",
            "state": "expired-state",
        },
    )

    assert response.status_code == 400
    assert "expired" in response.json()["detail"].lower()


def test_reject_state_without_valid_user_id(
    publishing_setup,
    monkeypatch,
):
    monkeypatch.setattr(
        github_app_api.state_serializer,
        "loads",
        lambda *args, **kwargs: {"user_id": True},
    )

    response = publishing_setup["client"].get(
        "/github-app/callback",
        params={
            "installation_id": 555555,
            "setup_action": "install",
            "state": "signed-state",
        },
    )

    assert response.status_code == 400


def test_reject_non_dictionary_signed_state(
    publishing_setup,
):
    malformed_state = github_app_api.state_serializer.dumps(
        ["unexpected", "payload"]
    )

    response = publishing_setup["client"].get(
        "/github-app/callback",
        params={
            "installation_id": 555555,
            "setup_action": "install",
            "state": malformed_state,
        },
    )

    assert response.status_code == 400


def test_reject_inactive_user(
    publishing_setup,
):
    user = publishing_setup["user1"]
    user.is_active = False
    publishing_setup["db"].commit()

    response = callback(
        publishing_setup["client"],
        555555,
        user.id,
    )

    assert response.status_code == 401


def test_installation_lookup_failure_returns_gateway_error(
    publishing_setup,
    monkeypatch,
):
    def fail_lookup(installation_id):
        raise RuntimeError("GitHub unavailable")

    monkeypatch.setattr(
        github_app_api,
        "get_installation_details",
        fail_lookup,
    )

    response = callback(
        publishing_setup["client"],
        555555,
        publishing_setup["user1"].id,
    )

    assert response.status_code == 502


def test_database_failure_rolls_back_installation(
    publishing_setup,
    monkeypatch,
):
    mock_installation_details(monkeypatch)

    db = publishing_setup["db"]
    original_commit = db.commit

    def fail_commit():
        raise RuntimeError("Database unavailable")

    monkeypatch.setattr(db, "commit", fail_commit)

    response = callback(
        publishing_setup["client"],
        555555,
        publishing_setup["user1"].id,
    )

    assert response.status_code == 500

    monkeypatch.setattr(db, "commit", original_commit)

    connection = (
        db.query(GitHubConnection)
        .filter(GitHubConnection.installation_id == 555555)
        .first()
    )

    assert connection is None
