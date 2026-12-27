from sqlalchemy.orm import Session

from app.models import (
    DocumentationReview,
    DocumentationSuggestion,
)

from app.analysis.documentation_suggestion_validator import (
    validate_documentation_suggestion,
    SourceValidationError,
)

from app.services.documentation_history import (
    record_suggestion_event,
)


REQUIRED_SUGGESTION_FIELDS = (
    "documentation_file",
    "proposed_content",
    "reason",
)

OPTIONAL_STRING_FIELDS = (
    "source_file",
    "existing_content",
    "related_code_component",
    "code_evidence",
    "consequence_if_not_updated",
)

VALIDATION_STATUSES = {
    "verified",
    "partially_supported",
    "unsupported",
    "unverifiable",
}

ANALYSIS_DETAIL_FIELDS = (
    "code_analysis",
    "documentation_analysis",
    "program_file_coverage",
    "limitations",
)


def _normalize_text(value) -> str:
    """Normalize whitespace for duplicate comparison."""
    if value is None:
        return ""

    return " ".join(str(value).split())


def _normalize_path(value) -> str:
    """Normalize file paths for duplicate comparison."""
    return (
        str(value or "")
        .replace("\\", "/")
        .strip()
        .casefold()
    )


def _suggestion_identity(item) -> tuple:
    """
    Identify an identical suggestion.

    Source file is included so that equivalent documentation proposals
    originating from different program files are not incorrectly
    treated as duplicates.

    Status is deliberately excluded. A rejected or approved proposal
    must not be recreated as a new suggestion.
    """
    if isinstance(item, dict):
        source_file = item.get("source_file")
        documentation_file = item.get("documentation_file")
        existing_content = item.get("existing_content")
        proposed_content = item.get("proposed_content")
        related_code_component = item.get(
            "related_code_component"
        )
    else:
        source_file = getattr(item, "source_file", None)
        documentation_file = item.documentation_file
        existing_content = item.existing_content
        proposed_content = item.proposed_content
        related_code_component = item.related_code_component

    return (
        _normalize_path(source_file),
        _normalize_path(documentation_file),
        _normalize_text(existing_content),
        _normalize_text(proposed_content),
        _normalize_text(related_code_component),
    )


def _validate_suggestion_item(item: dict, index: int) -> dict:
    """
    Validate and normalize one generated suggestion.

    Required fields must contain non-empty strings.
    Optional fields must contain strings or None.
    """
    if not isinstance(item, dict):
        raise ValueError(
            f"Suggested update at index {index} must be a dictionary"
        )

    validated = dict(item)

    for field in REQUIRED_SUGGESTION_FIELDS:
        value = validated.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Missing required suggestion field: {field}"
            )

    for field in OPTIONAL_STRING_FIELDS:
        value = validated.get(field)

        if value is not None and not isinstance(value, str):
            raise ValueError(
                f"Suggested update at index {index} has an invalid "
                f"'{field}' field"
            )

    if isinstance(validated.get("source_file"), str):
        validated["source_file"] = (
            validated["source_file"].strip() or None
        )

    return validated


def _validate_analysis(analysis: dict) -> list:
    """
    Validate the analysis structure before persistence.

    An empty suggested_updates list is valid and represents an
    analysis that produced no new documentation proposals.
    """
    if not isinstance(analysis, dict):
        raise ValueError("Analysis must be a dictionary")

    documentation_analysis = analysis.get("documentation_analysis")

    if not isinstance(documentation_analysis, dict):
        raise ValueError(
            "Documentation analysis must be a dictionary"
        )

    if "suggested_updates" not in analysis:
        raise ValueError(
            "Suggested updates section is missing"
        )

    suggested_updates = analysis["suggested_updates"]

    if not isinstance(suggested_updates, list):
        raise ValueError(
            "Suggested updates must be a list"
        )

    return [
        _validate_suggestion_item(item, index)
        for index, item in enumerate(suggested_updates)
    ]


def _build_analysis_details(analysis: dict) -> dict:
    """
    Extract structured analysis findings for JSON persistence.

    Suggestions are stored separately in DocumentationSuggestion.
    This field preserves the analysis that explains those suggestions
    and records findings that did not become actionable proposals.
    """
    return {
        field: analysis.get(field)
        for field in ANALYSIS_DETAIL_FIELDS
        if field in analysis
    }


def _merge_analysis_details(
    existing_details,
    new_analysis: dict,
) -> dict:
    """
    Preserve the original analysis and append subsequent analysis runs.

    Re-analysis must not erase findings from the original review.
    """
    new_details = _build_analysis_details(new_analysis)

    if not isinstance(existing_details, dict) or not existing_details:
        return new_details

    merged_details = dict(existing_details)

    additional_analyses = merged_details.get(
        "additional_analyses",
        [],
    )

    if not isinstance(additional_analyses, list):
        additional_analyses = []

    additional_analyses = list(additional_analyses)
    additional_analyses.append(new_details)

    merged_details["additional_analyses"] = additional_analyses

    return merged_details


def _prepare_suggestion_validation(
    item: dict,
    repository_path: str | None,
) -> dict:
    """
    Independently validate a generated suggestion against repository
    source code.

    Failure to validate a suggestion does not silently mark it verified.
    """
    if not repository_path:
        return {
            "validation_status": "unverifiable",
            "validation_details": (
                "Repository source was not available during "
                "documentation analysis. The suggestion could "
                "not be independently validated."
            ),
        }

    try:
        validation = validate_documentation_suggestion(
            repository_path=repository_path,
            suggestion=item,
        )

    except SourceValidationError as error:
        return {
            "validation_status": "unverifiable",
            "validation_details": (
                "Source validation could not be completed: "
                f"{error}"
            ),
        }

    if not isinstance(validation, dict):
        return {
            "validation_status": "unverifiable",
            "validation_details": (
                "The source validator returned an invalid result."
            ),
        }

    validation_status = validation.get(
        "validation_status",
        "unverifiable",
    )

    if validation_status not in VALIDATION_STATUSES:
        validation_status = "unverifiable"

    validation_details = validation.get(
        "validation_details",
        "Validation details were not provided.",
    )

    if not isinstance(validation_details, str):
        validation_details = "Validation details were unavailable."

    matched_files = validation.get(
        "matched_source_files",
        [],
    )

    if not isinstance(matched_files, list):
        matched_files = []

    safe_matched_files = [
        path for path in matched_files
        if isinstance(path, str) and path.strip()
    ]

    if safe_matched_files:
        validation_details += (
            " Matched source files: "
            + ", ".join(safe_matched_files)
            + "."
        )

    return {
        "validation_status": validation_status,
        "validation_details": validation_details,
    }


def _create_suggestions(
    db: Session,
    review: DocumentationReview,
    suggested_updates: list,
    created_by_id: int,
    repository_path: str | None = None,
) -> list:
    """
    Create only genuinely new suggestions.

    Existing suggestions and their review histories remain untouched.
    Duplicate proposals within the same AI response are also skipped.
    """
    created_suggestions = []

    existing_suggestions = list(review.suggestions or [])

    known_identities = {
        _suggestion_identity(suggestion)
        for suggestion in existing_suggestions
    }

    for item in suggested_updates:
        identity = _suggestion_identity(item)

        if identity in known_identities:
            continue

        validation = _prepare_suggestion_validation(
            item=item,
            repository_path=repository_path,
        )

        suggestion = DocumentationSuggestion(
            review_id=review.id,
            source_file=item.get("source_file"),
            documentation_file=item["documentation_file"],
            existing_content=item.get("existing_content"),
            proposed_content=item["proposed_content"],
            related_code_component=item.get(
                "related_code_component"
            ),
            reason=item["reason"],
            code_evidence=item.get("code_evidence"),
            consequence_if_not_updated=item.get(
                "consequence_if_not_updated"
            ),
            status="pending",
            validation_status=validation["validation_status"],
            validation_details=validation["validation_details"],
        )

        db.add(suggestion)
        db.flush()

        record_suggestion_event(
            db=db,
            suggestion_id=suggestion.id,
            event_type="created",
            actor_id=created_by_id,
            new_content=suggestion.proposed_content,
            details=(
                "Documentation suggestion created. "
                "Initial source validation: "
                f"{suggestion.validation_status}."
            ),
        )

        created_suggestions.append(suggestion)
        known_identities.add(identity)

    return created_suggestions


def save_documentation_analysis(
    db: Session,
    analysis: dict,
    project_version_id: int,
    created_by_id: int,
    repository_path: str | None = None,
    commit: bool = True,
) -> DocumentationReview:
    """
    Create a new documentation review and persist its findings
    and suggestions.

    The caller may disable committing when the review must be saved
    together with other records in a larger transaction.
    """
    suggested_updates = _validate_analysis(analysis)
    documentation_analysis = analysis["documentation_analysis"]

    try:
        summary = documentation_analysis.get(
            "summary",
            "Documentation analysis completed.",
        )

        if not isinstance(summary, str) or not summary.strip():
            summary = "Documentation analysis completed."

        review = DocumentationReview(
            project_version_id=project_version_id,
            created_by_id=created_by_id,
            title="AI Documentation Review",
            analysis_summary=summary,
            analysis_details=_build_analysis_details(analysis),
            status="pending",
        )

        db.add(review)
        db.flush()

        _create_suggestions(
            db=db,
            review=review,
            suggested_updates=suggested_updates,
            created_by_id=created_by_id,
            repository_path=repository_path,
        )

        db.flush()

        if commit:
            db.commit()

        db.refresh(review)

        return review

    except Exception:
        db.rollback()
        raise


def append_documentation_suggestions(
    db: Session,
    review: DocumentationReview,
    analysis: dict,
    created_by_id: int,
    repository_path: str | None = None,
    commit: bool = True,
) -> list:
    """
    Append genuinely new suggestions and preserve the new analysis
    findings on an existing review.

    This function never recreates identical suggestions and never
    changes the status or history of existing suggestions.

    If no new suggestions are found, an empty list is returned.
    The analysis findings are still retained.
    """
    suggested_updates = _validate_analysis(analysis)

    try:
        review.analysis_details = _merge_analysis_details(
            existing_details=review.analysis_details,
            new_analysis=analysis,
        )

        created_suggestions = _create_suggestions(
            db=db,
            review=review,
            suggested_updates=suggested_updates,
            created_by_id=created_by_id,
            repository_path=repository_path,
        )

        db.flush()

        if commit:
            db.commit()

            for suggestion in created_suggestions:
                db.refresh(suggestion)

            db.refresh(review)

        return created_suggestions

    except Exception:
        db.rollback()
        raise