
import os
import time

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from google.genai import types
from sqlalchemy import inspect, text

from app.api.documentation_publish import (
    router as documentation_publish_router,
)
from app.database.db import engine, Base

from app.models import (
    User,
    Project,
    ProjectVersion,
    DocumentationReview,
    DocumentationSuggestion,
    GitHubConnection,
    VersionPerformanceHistory,
    DocumentationPublication,
    DocumentationPublicationFile,
)

from app.api.auth import router as auth_router
from app.api.projects import router as project_router
from app.api.uploads import router as upload_router
from app.api.github import router as github_router
from app.api.documentation import router as documentation_router
from app.api.github_app import router as github_app_router
from app.api.github_publish import router as github_publish_router
from app.api.github_publication_history import (
    router as github_publication_history_router,
)
from app.api.performance import router as performance_router

from app.ai.gemini_client import (
    create_gemini_client,
    get_gemini_model,
)


# Create any missing database tables.
Base.metadata.create_all(bind=engine)


def ensure_documentation_source_file_column():
    """
    Safely add source_file to existing documentation_suggestions tables.

    create_all() creates missing tables but does not add new columns
    to tables that already exist.

    This migration is intentionally limited to the new nullable
    source_file column. Existing suggestion records remain valid.
    """
    table_name = "documentation_suggestions"

    inspector = inspect(engine)

    if not inspector.has_table(table_name):
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns(table_name)
    }

    if "source_file" in existing_columns:
        return

    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE documentation_suggestions "
                "ADD COLUMN source_file VARCHAR(1000)"
            )
        )


# Run the compatibility migration after table creation.
ensure_documentation_source_file_column()


app = FastAPI(
    title="SynCode API",
    description="Backend API for code and documentation analysis",
    version="1.0.0",
)


app.include_router(auth_router)
app.include_router(project_router)
app.include_router(upload_router)
app.include_router(github_router)
app.include_router(documentation_router)
app.include_router(github_app_router)
app.include_router(github_publish_router)
app.include_router(github_publication_history_router)
app.include_router(performance_router)
app.include_router(documentation_publish_router)


@app.get("/")
def home():
    return {"message": "Welcome to SynCode API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get(
    "/health/gemini",
    tags=["Health"],
    summary="Check Gemini API connectivity",
)
def gemini_health_check():
    start_time = time.perf_counter()

    try:
        model = get_gemini_model()
        client = create_gemini_client()

        response = client.models.generate_content(
            model=model,
            contents="Reply with OK.",
            config=types.GenerateContentConfig(
                temperature=0,
                max_output_tokens=8,
            ),
        )

        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        if not response or not response.text:
            return JSONResponse(
                status_code=503,
                content={
                    "connected": False,
                    "model": model,
                    "response_time_ms": elapsed_ms,
                    "error_category": "empty_response",
                    "message": (
                        "Gemini API responded without generating text."
                    ),
                },
            )

        return {
            "connected": True,
            "model": model,
            "response_time_ms": elapsed_ms,
            "message": "Gemini API is responding successfully.",
            "test_response": response.text.strip(),
        }

    except ValueError as exc:
        error_category = "configuration_error"
        error_message = str(exc)

    except Exception as exc:
        error_category = type(exc).__name__
        error_message = str(exc) or "No additional error details available."

    elapsed_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2,
    )

    api_key = os.getenv("GEMINI_API_KEY")

    if api_key:
        error_message = error_message.replace(api_key, "[REDACTED]")

    return JSONResponse(
        status_code=503,
        content={
            "connected": False,
            "model": os.getenv("GEMINI_MODEL"),
            "response_time_ms": elapsed_ms,
            "error_category": error_category,
            "message": error_message[:500],
        },
    )
