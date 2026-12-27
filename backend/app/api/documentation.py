
import traceback
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database.db import get_db

from app.models import (
    Project,
    ProjectVersion,
    DocumentationReview,
    DocumentationSuggestion,
    User,
)

from app.security.authentication import get_current_user

from app.schemas import (
    DocumentationReviewResponse,
    DocumentationSuggestionResponse,
    DocumentationSuggestionEdit,
)

from app.ai.suggestion_generator import (
    generate_documentation_suggestions,
    GeminiGenerationError,
)

from app.services.documentation_persistence import (
    save_documentation_analysis,
    append_documentation_suggestions,
)

from app.services.documentation_decision import decide_suggestion
from app.services.documentation_editing import edit_suggestion
from app.services.documentation_status import update_review_status

from app.services.documentation_impact_service import (
    analyze_repository_documentation,
    DocumentationImpactError,
)

from app.services.documentation_history import (
    get_suggestion_history,
    record_suggestion_event,
)

from app.services.performance_history_service import (
    save_performance_history_batch,
)


router = APIRouter(
    prefix="/documentation",
    tags=["Documentation Review"],
)


# ---------------------------------------------------------
# RESPONSE SCHEMAS
# ---------------------------------------------------------

class DocumentationSuggestionHistoryResponse(BaseModel):
    id: int
    suggestion_id: int
    actor_id: int | None
    event_type: str
    previous_content: str | None
    new_content: str | None
    details: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------
# REQUEST SCHEMAS
# ---------------------------------------------------------

class DocumentationAnalysisRequest(BaseModel):
    code_changes: str = Field(min_length=1)
    existing_documentation: str = ""


# ---------------------------------------------------------
# OWNERSHIP HELPERS
# ---------------------------------------------------------

def get_owned_review(
    review_id: int,
    db: Session,
    current_user: User,
):
    review = (
        db.query(DocumentationReview)
        .join(
            ProjectVersion,
            DocumentationReview.project_version_id == ProjectVersion.id,
        )
        .join(
            Project,
            ProjectVersion.project_id == Project.id,
        )
        .filter(
            DocumentationReview.id == review_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )

    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documentation review not found",
        )

    return review


def get_owned_suggestion(
    suggestion_id: int,
    db: Session,
    current_user: User,
):
    suggestion = (
        db.query(DocumentationSuggestion)
        .join(
            DocumentationReview,
            DocumentationSuggestion.review_id == DocumentationReview.id,
        )
        .join(
            ProjectVersion,
            DocumentationReview.project_version_id == ProjectVersion.id,
        )
        .join(
            Project,
            ProjectVersion.project_id == Project.id,
        )
        .filter(
            DocumentationSuggestion.id == suggestion_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )

    if suggestion is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documentation suggestion not found",
        )

    return suggestion


def _get_previous_version(
    db: Session,
    version: ProjectVersion,
):
    return (
        db.query(ProjectVersion)
        .filter(
            ProjectVersion.project_id == version.project_id,
            ProjectVersion.version_number < version.version_number,
        )
        .order_by(ProjectVersion.version_number.desc())
        .first()
    )


def _serialize_suggestions(suggestions):
    return [
        DocumentationSuggestionResponse.model_validate(item)
        for item in suggestions
    ]


def _load_review_suggestions(
    db: Session,
    review_id: int,
):
    """
    Explicitly reload suggestions from the database.

    This avoids relying on a potentially stale ORM relationship
    after new suggestions have been inserted.
    """
    return (
        db.query(DocumentationSuggestion)
        .filter(
            DocumentationSuggestion.review_id == review_id
        )
        .order_by(DocumentationSuggestion.id.asc())
        .populate_existing()
        .all()
    )


# ---------------------------------------------------------
# MANUAL DOCUMENTATION ANALYSIS
# ---------------------------------------------------------

@router.post(
    "/versions/{version_id}/analyze",
    status_code=status.HTTP_201_CREATED,
)
def analyze_documentation(
    version_id: int,
    request: DocumentationAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version = (
        db.query(ProjectVersion)
        .join(
            Project,
            ProjectVersion.project_id == Project.id,
        )
        .filter(
            ProjectVersion.id == version_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project version not found",
        )

    try:
        analysis = generate_documentation_suggestions(
            code_changes=request.code_changes,
            existing_documentation=request.existing_documentation,
        )

    except GeminiGenerationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error

    except ValueError as error:
        # Invalid or malformed AI-generated responses are upstream
        # generation failures, not invalid client requests.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error

    try:
        review = save_documentation_analysis(
            db=db,
            analysis=analysis,
            project_version_id=version.id,
            created_by_id=current_user.id,
        )

        suggestions = _load_review_suggestions(
            db,
            review.id,
        )

        return {
            "message": "Documentation analysis completed successfully",
            "review": DocumentationReviewResponse.model_validate(review),
            "suggestions": _serialize_suggestions(suggestions),
        }

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save documentation analysis",
        )


# ---------------------------------------------------------
# REPOSITORY DOCUMENTATION ANALYSIS
# ---------------------------------------------------------

@router.post(
    "/versions/{version_id}/analyze-repository",
    status_code=status.HTTP_201_CREATED,
)
def analyze_repository_documentation_endpoint(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    version = (
        db.query(ProjectVersion)
        .join(
            Project,
            ProjectVersion.project_id == Project.id,
        )
        .filter(
            ProjectVersion.id == version_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )

    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project version not found",
        )

    if not version.storage_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository storage path is unavailable",
        )

    previous_version = _get_previous_version(db, version)

    try:
        result = analyze_repository_documentation(
            version.storage_path,
            previous_version.storage_path
            if previous_version is not None
            else None,
        )

    except DocumentationImpactError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    except GeminiGenerationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    except Exception:
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Repository documentation analysis failed",
        )

    if not isinstance(result, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Repository analysis returned an invalid response",
        )

    analysis = result.get("analysis")

    if not isinstance(analysis, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Repository analysis returned an invalid AI response",
        )

    performance_analysis = result.get("performance_analysis")

    if (
        performance_analysis is not None
        and not isinstance(performance_analysis, dict)
    ):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Repository analysis returned invalid performance data",
        )

    # The repository analysis service keeps the complete analysed-file
    # inventory alongside its repository summary. Support the top-level
    # form as well for compatibility with service responses that expose it
    # directly.
    repository_analysis = result.get("repository_analysis", {})

    if not isinstance(repository_analysis, dict):
        repository_analysis = {}

    program_files = result.get("program_files")

    if not isinstance(program_files, list):
        program_files = repository_analysis.get("program_files", [])

    if not isinstance(program_files, list):
        program_files = []

    ai_context_summary = result.get("ai_context_summary", {})

    if not isinstance(ai_context_summary, dict):
        ai_context_summary = {}

    # Persist the complete repository-level context with the review.
    # The response already exposed these fields, but without copying them
    # into `analysis`, the saved review lost the analysed-file inventory
    # when the API response was fetched again later.
    ai_status = result.get(
        "ai_status",
        analysis.get("ai_status", "available"),
    )
    ai_error = result.get("ai_error")

    changed_components = result.get("changed_components", [])
    if not isinstance(changed_components, list):
        changed_components = []

    impact_analysis = result.get("impact_analysis", {})
    if not isinstance(impact_analysis, dict):
        impact_analysis = {}

    documentation_impact = result.get("documentation_impact", {})
    if not isinstance(documentation_impact, dict):
        documentation_impact = {}

    documentation_impact_graph = result.get(
        "documentation_impact_graph",
        {},
    )
    if not isinstance(documentation_impact_graph, dict):
        documentation_impact_graph = {}

    # Store a consistent inventory in both locations. This preserves
    # every analysed program file, including files with no suggestions.
    analysis["program_files"] = program_files
    analysis["repository_analysis"] = {
        **repository_analysis,
        "program_files": program_files,
    }
    analysis["ai_context_summary"] = ai_context_summary
    analysis["ai_status"] = ai_status
    analysis["ai_error"] = ai_error
    analysis["changed_components"] = changed_components
    analysis["impact_analysis"] = impact_analysis
    analysis["documentation_impact"] = documentation_impact
    analysis["documentation_impact_graph"] = documentation_impact_graph

    benchmark_records = []

    if performance_analysis is not None:
        current_benchmark = performance_analysis.get("current_version")

        if current_benchmark is not None:
            if not isinstance(current_benchmark, dict):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Invalid current-version benchmark data",
                )

            benchmark_records.append({
                "project_version_id": version.id,
                "performance_data": current_benchmark,
            })

        previous_benchmark = performance_analysis.get("previous_version")

        if (
            previous_version is not None
            and previous_benchmark is not None
        ):
            if not isinstance(previous_benchmark, dict):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Invalid previous-version benchmark data",
                )

            benchmark_records.append({
                "project_version_id": previous_version.id,
                "performance_data": previous_benchmark,
            })

    try:
        review = save_documentation_analysis(
            db=db,
            analysis=analysis,
            project_version_id=version.id,
            created_by_id=current_user.id,
            repository_path=version.storage_path,
            commit=False,
        )

        if benchmark_records:
            save_performance_history_batch(
                db=db,
                records=benchmark_records,
                commit=False,
            )

        db.commit()
        db.refresh(review)

        suggestions = _load_review_suggestions(
            db,
            review.id,
        )

        return {
            "message": (
                "Repository documentation analysis completed successfully"
            ),
            "analysis_mode": (
                "version_comparison"
                if previous_version is not None
                else "initial_analysis"
            ),
            "previous_version_id": (
                previous_version.id
                if previous_version is not None
                else None
            ),
            "version_id": version.id,
            "ai_status": ai_status,
            "ai_error": ai_error,
            "changed_components": changed_components,
            "impact_analysis": impact_analysis,
            "documentation_impact": documentation_impact,
            "documentation_impact_graph": documentation_impact_graph,

            # Every analysed program file is returned, including files
            # that produced no documentation suggestions.
            "program_files": program_files,
            "repository_analysis": repository_analysis,
            "ai_context_summary": ai_context_summary,

            "performance_analysis": performance_analysis,
            "review": DocumentationReviewResponse.model_validate(review),
            "suggestions": _serialize_suggestions(suggestions),
        }

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save repository documentation analysis",
        )


# ---------------------------------------------------------
# GENERATE AGAIN
# APPENDS NEW SUGGESTIONS TO THE EXISTING REVIEW
# ---------------------------------------------------------

@router.post("/reviews/{review_id}/suggestions/{suggestion_id}/generate-again")
def generate_alternative_for_suggestion(
    review_id: int,
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate one alternative for the exact selected documentation issue.

    The selected suggestion is never edited or reopened. A new suggestion
    row is appended, including when the selected row is approved/rejected.
    """
    review = get_owned_review(review_id, db, current_user)
    target = get_owned_suggestion(suggestion_id, db, current_user)

    if target.review_id != review.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suggestion does not belong to this documentation review.",
        )

    version = review.project_version

    if version is None or not version.storage_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository storage path is unavailable",
        )

    # Keep the issue anchor fixed. The model may vary the proposed solution,
    # but it is not allowed to select another file/component/problem.
    target_file = (target.documentation_file or "").replace("\\", "/").strip()
    target_source_file = (target.source_file or "").replace("\\", "/").strip()
    target_existing = target.existing_content or ""
    target_component = (target.related_code_component or "").strip()

    code_context = f"""
TARGETED ALTERNATIVE GENERATION — STRICT SCOPE
Generate exactly ONE new alternative proposal for the SAME issue represented below.
Do not perform a repository-wide review. Do not create suggestions for other files,
other components, or other documentation issues. Keep the factual purpose and issue
anchor unchanged, but produce a meaningfully different, technically accurate proposed
solution. Do not merely change wording. Use source evidence; do not invent APIs or behaviour.

Exact documentation file: {target_file}
Exact program source file: {target_source_file or 'Not specified'}
Exact related code component: {target_component or 'Not specified'}
Issue reason: {target.reason or 'Not specified'}
Code evidence from the original finding: {target.code_evidence or 'Not supplied'}
Consequence if not updated: {target.consequence_if_not_updated or 'Not specified'}
Previously proposed alternative (must not be repeated verbatim):
{target.proposed_content or ''}

Return the normal validated documentation-analysis JSON structure, with exactly one
suggested_updates entry. The documentation_file must be the exact file above.
""".strip()

    try:
        analysis = generate_documentation_suggestions(
            code_changes=code_context,
            existing_documentation=target_existing,
            previous_suggestions=[{
                "source_file": target_source_file or None,
                "documentation_file": target_file,
                "existing_content": target_existing,
                "proposed_content": target.proposed_content or "",
                "related_code_component": target_component,
                "reason": target.reason or "",
                "status": target.status,
            }],
        )

        if not isinstance(analysis, dict):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI returned an invalid analysis response.",
            )

        generated_updates = analysis.get("suggested_updates")

        if not isinstance(generated_updates, list):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI returned an invalid suggestions list.",
            )

        # Accept only a genuinely new proposed content. Anchor fields are
        # assigned from the database, never trusted from the model response.
        alternative = next((
            item for item in generated_updates
            if isinstance(item, dict)
            and isinstance(item.get("proposed_content"), str)
            and item["proposed_content"].strip()
            and item["proposed_content"].strip() != (target.proposed_content or "").strip()
        ), None)

        if alternative is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="AI did not produce a distinct alternative for this exact issue. Generate again to retry.",
            )

        alternative = dict(alternative)

        # Preserve the original program-file association.
        alternative["source_file"] = target_source_file or None
        alternative["documentation_file"] = target_file
        alternative["existing_content"] = target_existing
        alternative["related_code_component"] = target.related_code_component

        alternative.setdefault(
            "reason",
            target.reason or "Alternative proposal for the selected documentation issue.",
        )
        alternative.setdefault("code_evidence", target.code_evidence)
        alternative.setdefault(
            "consequence_if_not_updated",
            target.consequence_if_not_updated,
        )

        analysis["suggested_updates"] = [alternative]

        new_suggestions = append_documentation_suggestions(
            db=db,
            review=review,
            analysis=analysis,
            created_by_id=current_user.id,
            repository_path=version.storage_path,
            commit=False,
        )

        if not new_suggestions:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This alternative already exists. Generate again for a different proposal.",
            )

        review.status = "pending"

        db.commit()
        db.refresh(review)

        for item in new_suggestions:
            db.refresh(item)

        return {
            "message": "A new alternative was created for the selected issue. Previous suggestions and their histories were preserved.",
            "review_id": review.id,
            "new_suggestions": _serialize_suggestions(new_suggestions),
            "suggestions": _serialize_suggestions(
                _load_review_suggestions(db, review.id)
            ),
        }

    except HTTPException:
        db.rollback()
        raise

    except GeminiGenerationError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate an alternative for this documentation issue.",
        )


# ---------------------------------------------------------
# GET ALL REVIEWS FOR A PROJECT
# ---------------------------------------------------------

@router.get(
    "/projects/{project_id}/reviews",
    response_model=list[DocumentationReviewResponse],
)
def get_documentation_reviews(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = (
        db.query(Project)
        .filter(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
        .first()
    )

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return (
        db.query(DocumentationReview)
        .join(
            ProjectVersion,
            DocumentationReview.project_version_id == ProjectVersion.id,
        )
        .filter(ProjectVersion.project_id == project_id)
        .all()
    )


# ---------------------------------------------------------
# GET SINGLE REVIEW
# ---------------------------------------------------------

@router.get(
    "/reviews/{review_id}",
    response_model=DocumentationReviewResponse,
)
def get_documentation_review(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_owned_review(review_id, db, current_user)


# ---------------------------------------------------------
# GET ALL SUGGESTIONS FOR A REVIEW
# ---------------------------------------------------------

@router.get(
    "/reviews/{review_id}/suggestions",
    response_model=list[DocumentationSuggestionResponse],
)
def get_documentation_suggestions(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    review = get_owned_review(review_id, db, current_user)

    return _load_review_suggestions(
        db,
        review.id,
    )


# ---------------------------------------------------------
# EDIT DOCUMENTATION SUGGESTION
# ---------------------------------------------------------

@router.patch(
    "/suggestions/{suggestion_id}",
    response_model=DocumentationSuggestionResponse,
)
def update_documentation_suggestion(
    suggestion_id: int,
    edit_data: DocumentationSuggestionEdit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suggestion = get_owned_suggestion(
        suggestion_id,
        db,
        current_user,
    )

    try:
        return edit_suggestion(
            db,
            suggestion,
            edit_data.proposed_content,
            actor_id=current_user.id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error


# ---------------------------------------------------------
# APPROVE DOCUMENTATION SUGGESTION
# ---------------------------------------------------------

@router.post(
    "/suggestions/{suggestion_id}/approve",
    response_model=DocumentationSuggestionResponse,
)
def approve_documentation_suggestion(
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suggestion = get_owned_suggestion(
        suggestion_id,
        db,
        current_user,
    )

    review = suggestion.review

    try:
        decided_suggestion = decide_suggestion(
            db,
            suggestion,
            "approved",
            actor_id=current_user.id,
            commit=False,
        )

        update_review_status(
            db,
            review,
            commit=False,
        )

        db.commit()
        db.refresh(decided_suggestion)

        return decided_suggestion

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not approve documentation suggestion",
        )


# ---------------------------------------------------------
# REJECT DOCUMENTATION SUGGESTION
# ---------------------------------------------------------

@router.post(
    "/suggestions/{suggestion_id}/reject",
    response_model=DocumentationSuggestionResponse,
)
def reject_documentation_suggestion(
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suggestion = get_owned_suggestion(
        suggestion_id,
        db,
        current_user,
    )

    review = suggestion.review

    try:
        decided_suggestion = decide_suggestion(
            db,
            suggestion,
            "rejected",
            actor_id=current_user.id,
            commit=False,
        )

        update_review_status(
            db,
            review,
            commit=False,
        )

        db.commit()
        db.refresh(decided_suggestion)

        return decided_suggestion

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not reject documentation suggestion",
        )


# ---------------------------------------------------------
# GET CURRENT DOCUMENTATION FILE CONTENT
# ---------------------------------------------------------

@router.get("/suggestions/{suggestion_id}/current-documentation")
def get_current_documentation_for_suggestion(
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suggestion = get_owned_suggestion(
        suggestion_id,
        db,
        current_user,
    )

    review = suggestion.review
    version = review.project_version if review is not None else None

    if version is None or not version.storage_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository storage path is unavailable",
        )

    documentation_file = suggestion.documentation_file

    if not documentation_file or not documentation_file.strip():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documentation file path is unavailable",
        )

    try:
        repository_root = Path(version.storage_path).resolve(strict=True)

        if not repository_root.is_dir():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Repository directory was not found",
            )

        requested_file = (
            repository_root / documentation_file
        ).resolve(strict=True)

        try:
            requested_file.relative_to(repository_root)

        except ValueError as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Documentation file path is outside the repository",
            ) from error

        if not requested_file.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Documentation file was not found",
            )

        content = requested_file.read_text(encoding="utf-8")

    except HTTPException:
        raise

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documentation file was not found",
        ) from error

    except UnicodeDecodeError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Documentation file is not valid UTF-8 text",
        ) from error

    except OSError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not read the documentation file",
        ) from error

    return {
        "documentation_file": documentation_file,
        "content": content,
    }


# ---------------------------------------------------------
# GET SUGGESTION REVIEW HISTORY
# ---------------------------------------------------------

@router.get(
    "/suggestions/{suggestion_id}/history",
    response_model=list[DocumentationSuggestionHistoryResponse],
)
def get_documentation_suggestion_history(
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suggestion = get_owned_suggestion(
        suggestion_id,
        db,
        current_user,
    )

    return get_suggestion_history(db, suggestion.id)


# ---------------------------------------------------------
# GET REVIEW STATUS
# ---------------------------------------------------------

@router.get("/reviews/{review_id}/status")
def get_documentation_review_status(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    review = get_owned_review(
        review_id,
        db,
        current_user,
    )

    return {
        "review_id": review.id,
        "status": review.status,
    }


# ---------------------------------------------------------
# REUSE REJECTED DOCUMENTATION SUGGESTION
# ---------------------------------------------------------

@router.post("/suggestions/{suggestion_id}/reuse")
def reuse_documentation_suggestion(
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_suggestion(suggestion_id, db, current_user)

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Suggestions are immutable after approval or rejection. Use Generate Again to create a new alternative with its own review history.",
    )
