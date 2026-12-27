import json
import logging
import os
import re
import time

from google.genai import types
from google.genai.errors import APIError

from app.ai.gemini_client import create_gemini_client, get_gemini_model
from app.ai.prompt_builder import build_analysis_prompt

logger = logging.getLogger(__name__)

GEMINI_RATE_LIMIT_MAX_RETRIES = 1
GEMINI_RATE_LIMIT_DEFAULT_DELAY_SECONDS = 15.0
GEMINI_RATE_LIMIT_MAX_DELAY_SECONDS = 90.0


class GeminiGenerationError(ValueError):
    pass


def _safe_error_message(error: Exception) -> str:
    message = str(error).strip()
    secrets = [os.getenv("GEMINI_API_KEY"), os.getenv("GOOGLE_API_KEY")]

    for secret in secrets:
        if secret:
            message = message.replace(secret, "[REDACTED]")

    if not message:
        message = "No additional error details were provided."

    return message[:1000]


def _is_input_token_quota_error(error: Exception) -> bool:
    message = str(error).casefold()
    markers = (
        "generate_content_free_tier_input_token_count",
        "generatecontentinputtokenspermodelperminute",
        "input tokens per minute limit exceeded",
        "input_token_count",
    )
    return any(marker in message for marker in markers)


def _is_rate_limit_error(error: Exception) -> bool:
    status = getattr(error, "status", None)
    code = getattr(error, "code", None)
    status_text = str(status or "").casefold()
    code_text = str(code or "").casefold()
    message = str(error).casefold()

    return (
        status == 429
        or code == 429
        or "resource_exhausted" in status_text
        or "resource_exhausted" in code_text
        or "resource_exhausted" in message
        or "too many requests" in message
        or "rate limit" in message
        or "quota exceeded" in message
    )


def _retry_delay_seconds(error: Exception) -> float:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)

    if headers is not None:
        try:
            retry_after = (
                headers.get("Retry-After")
                or headers.get("retry-after")
            )
            if retry_after is not None:
                delay = float(retry_after)
                if delay >= 0:
                    return delay
        except (TypeError, ValueError, AttributeError):
            pass

    message = str(error)
    patterns = (
        r"retry\s+(?:in|after)\s+(\d+(?:\.\d+)?)\s*(?:s|sec|secs|seconds?)",
        r"retryDelay[\"']?\s*[:=]\s*[\"'](\d+(?:\.\d+)?)s",
    )

    for pattern in patterns:
        match = re.search(pattern, message, flags=re.IGNORECASE)
        if match:
            try:
                return max(0.0, float(match.group(1)))
            except (TypeError, ValueError):
                pass

    return GEMINI_RATE_LIMIT_DEFAULT_DELAY_SECONDS


def _normalize_suggestion_text(value) -> str:
    if not isinstance(value, str):
        return ""

    return " ".join(value.replace("\\", "/").split()).casefold()


def _prepare_previous_suggestions(
    previous_suggestions: list | None,
) -> list:
    if previous_suggestions is None:
        return []

    if not isinstance(previous_suggestions, list):
        raise TypeError("Previous suggestions must be a list")

    prepared = []
    seen = set()

    for suggestion in previous_suggestions:
        if not isinstance(suggestion, dict):
            continue

        documentation_file = suggestion.get("documentation_file", "")
        source_file = suggestion.get("source_file", "")
        related_component = suggestion.get("related_code_component", "")
        existing_content = suggestion.get("existing_content", "")
        proposed_content = suggestion.get("proposed_content", "")
        status = suggestion.get("status", "unknown")
        reason = suggestion.get("reason", "")

        if not all(
            isinstance(value, str)
            for value in (
                documentation_file,
                source_file,
                related_component,
                existing_content,
                proposed_content,
                status,
                reason,
            )
        ):
            continue

        identity = (
            _normalize_suggestion_text(source_file),
            _normalize_suggestion_text(documentation_file),
            _normalize_suggestion_text(related_component),
            _normalize_suggestion_text(existing_content),
            _normalize_suggestion_text(proposed_content),
        )

        if identity in seen:
            continue

        seen.add(identity)

        prepared.append({
            "source_file": source_file,
            "documentation_file": documentation_file,
            "related_code_component": related_component,
            "existing_content": existing_content,
            "proposed_content": proposed_content,
            "status": status,
            "reason": reason,
        })

    return prepared


def _extract_expected_program_file_paths(
    code_changes: str,
) -> list | None:
    try:
        context = json.loads(code_changes)
    except (TypeError, json.JSONDecodeError):
        return None

    if not isinstance(context, dict):
        return None

    evidence = context.get("program_file_evidence")
    if not isinstance(evidence, list):
        return None

    paths = []

    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            raise ValueError(
                f"Program-file evidence at index {index} is not an object"
            )

        path = item.get("file_path")
        if not isinstance(path, str) or not path.strip():
            raise ValueError(
                f"Program-file evidence at index {index} has no valid file_path"
            )

        paths.append(path.replace("\\", "/"))

    if len(paths) != len(set(paths)):
        raise ValueError("Program-file evidence contains duplicate paths")

    return paths


def _validate_program_file_coverage(
    coverage,
    expected_program_file_paths: list | None = None,
) -> dict:
    if not isinstance(coverage, list):
        raise ValueError("program_file_coverage must be a JSON array")

    allowed_statuses = {
        "documented",
        "needs_update",
        "missing_documentation",
        "unable_to_assess",
    }

    validated = {}

    for index, item in enumerate(coverage):
        if not isinstance(item, dict):
            raise ValueError(
                f"Program-file coverage at index {index} must be a JSON object"
            )

        path = item.get("file_path")
        if not isinstance(path, str) or not path.strip():
            raise ValueError(
                f"Program-file coverage at index {index} has no valid file_path"
            )

        path = path.replace("\\", "/")

        if path in validated:
            raise ValueError(
                f"Duplicate program_file_coverage entry for '{path}'"
            )

        analysis_status = item.get("analysis_status")
        if not isinstance(analysis_status, str) or not analysis_status.strip():
            raise ValueError(
                f"Program-file coverage for '{path}' has no analysis_status"
            )

        documentation_status = item.get("documentation_status")
        if documentation_status not in allowed_statuses:
            raise ValueError(
                f"Program-file coverage for '{path}' has an invalid "
                "documentation_status"
            )

        related_documentation = item.get("related_documentation")
        if (
            not isinstance(related_documentation, list)
            or any(
                not isinstance(value, str) or not value.strip()
                for value in related_documentation
            )
        ):
            raise ValueError(
                f"Program-file coverage for '{path}' has invalid "
                "related_documentation"
            )

        finding = item.get("finding")
        limitation = item.get("limitation")

        if not isinstance(finding, str) or not finding.strip():
            raise ValueError(
                f"Program-file coverage for '{path}' has no finding"
            )

        if not isinstance(limitation, str):
            raise ValueError(
                f"Program-file coverage for '{path}' has an invalid limitation"
            )

        validated[path] = {
            **item,
            "file_path": path,
        }

    if expected_program_file_paths is not None:
        expected = [
            path.replace("\\", "/")
            for path in expected_program_file_paths
        ]
        actual = list(validated)

        missing = [
            path for path in expected
            if path not in validated
        ]
        unexpected = [
            path for path in actual
            if path not in set(expected)
        ]

        if missing or unexpected or len(actual) != len(expected):
            details = []

            if missing:
                details.append("missing: " + ", ".join(missing[:20]))

            if unexpected:
                details.append("unexpected: " + ", ".join(unexpected[:20]))

            raise ValueError(
                "program_file_coverage does not match the supplied "
                "program_file_evidence inventory ("
                + "; ".join(details)
                + ")"
            )

    return validated


def validate_analysis_response(
    data: dict,
    expected_program_file_paths: list | None = None,
) -> dict:
    if not isinstance(data, dict):
        raise ValueError("Gemini response must be a JSON object")

    required_sections = {
        "code_analysis": dict,
        "documentation_analysis": dict,
        "program_file_coverage": list,
        "suggested_updates": list,
        "limitations": list,
    }

    for section, expected_type in required_sections.items():
        if section not in data:
            raise ValueError(f"Missing response section: {section}")

        if not isinstance(data[section], expected_type):
            raise ValueError(f"Invalid type for response section: {section}")

    coverage_by_path = _validate_program_file_coverage(
        data["program_file_coverage"],
        expected_program_file_paths,
    )

    for index, suggestion in enumerate(data["suggested_updates"]):
        if not isinstance(suggestion, dict):
            raise ValueError(
                f"Suggestion at index {index} must be a JSON object"
            )

        required_fields = (
            "source_file",
            "documentation_file",
            "existing_content",
            "proposed_content",
            "related_code_component",
            "reason",
            "code_evidence",
            "consequence_if_not_updated",
        )

        for field in required_fields:
            value = suggestion.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Suggestion at index {index} has a missing or invalid "
                    f"'{field}' field"
                )

        source_path = suggestion["source_file"].replace("\\", "/")

        if expected_program_file_paths is not None:
            expected_paths = {
                path.replace("\\", "/")
                for path in expected_program_file_paths
            }

            if source_path not in expected_paths:
                raise ValueError(
                    f"Suggestion at index {index} references source_file "
                    f"'{source_path}' which is not in program_file_evidence"
                )

        coverage_item = coverage_by_path.get(source_path)

        if (
            coverage_item is not None
            and coverage_item["documentation_status"]
            not in {"needs_update", "missing_documentation"}
        ):
            raise ValueError(
                f"Suggestion at index {index} conflicts with the coverage "
                f"status for source_file '{source_path}'"
            )

    for index, limitation in enumerate(data["limitations"]):
        if not isinstance(limitation, str):
            raise ValueError(
                f"Limitation at index {index} must be a string"
            )

    return data


def _build_generation_prompt(
    code_changes: str,
    existing_documentation: str,
    previous_suggestions: list,
) -> str:
    prompt = build_analysis_prompt(
        code_changes=code_changes,
        existing_documentation=existing_documentation,
    )

    if not previous_suggestions:
        return prompt

    previous_context = json.dumps(
        previous_suggestions,
        indent=2,
        ensure_ascii=False,
    )

    prompt += """

REGENERATION: PREVIOUS DOCUMENTATION PROPOSALS AND COVERAGE

The following proposals already exist in this review. They may have
been approved, rejected, edited, or left pending.

Treat this information as review history. The supplied code evidence
and current documentation remain the source of truth.

CRITICAL DISTINCTION: A PREVIOUS PROPOSAL DOES NOT AUTOMATICALLY
RESOLVE AN ENTIRE TOPIC, FILE, COMPONENT, OR DOCUMENTATION GAP.

Evaluate the exact factual claims contained in each previous proposal.
Determine which specific claims were covered by its proposed_content.
Do not assume that every related claim, class, method, exception,
behaviour, or responsibility was also documented.

For example:

- An approved proposal documenting that OrderController catches
  AtlasFlowError covers that specific controller error-handling claim.
- It does NOT automatically document the AtlasFlowError class hierarchy.
- It does NOT automatically document subclasses such as
  IdempotencyConflict, InventoryError, OrderStateError, PaymentError,
  or ValidationError.
- If those subclasses and their distinct behaviours are present in
  the supplied source evidence and remain undocumented, they may
  justify a separate, independently useful proposal.

Apply these rules:

1. Inspect the exact source_file, documentation_file, existing_content,
   proposed_content, related_code_component, reason, and status
   of every previous proposal.

2. Treat an approved proposal as covering only the factual claims
   that are actually stated in its proposed_content. Do not treat
   approval as proof that every related documentation gap is resolved.

3. Treat a rejected proposal as a decision not to repeat that same
   correction. Do not reintroduce it unless the supplied source
   evidence establishes a materially different and independently
   justified correction.

4. Treat an edited proposal as review history. Do not recreate its
   earlier version or produce a wording-only variation of it.

5. Treat a pending proposal as already awaiting review.
   Do not create a duplicate of an existing suggestion.
   Do not create a wording-only variation of an existing suggestion.

6. You MAY create another proposal for the same documentation file,
   topic, or related code component when it covers a genuinely
   different and still-uncovered factual claim.

7. Before producing a new proposal, compare its factual scope with
   the previous proposed_content. It must add meaningful information
   that the previous proposal did not already cover.

8. Do not split one coherent documentation correction into multiple
   trivial proposals merely to increase the suggestion count.

9. Do not invent code behaviour, class responsibilities, exception
   semantics, or documentation requirements. Every new claim must
   be supported by the source evidence supplied in this request.

10. If a potentially useful claim is not supported by the supplied
    source context, do not guess. Mention the evidence limitation
    when appropriate.

11. Re-evaluate the complete current documentation against the
    supplied code evidence. Do not limit the analysis to the topic
    or component mentioned in previous proposals.

12. If distinct, evidence-supported and uncovered documentation
    corrections remain, return them in suggested_updates.

13. Return an empty suggested_updates list only when no distinct,
    evidence-supported documentation correction remains after
    evaluating the actual coverage of previous proposals.

14. If no new suggestion is justified, explain which relevant claims
    are already covered or why the remaining claims cannot safely
    be supported by the supplied evidence.

15. Never claim that an entire topic is resolved merely because
    one proposal concerning that topic was approved.

For every new suggestion:

- Include the exact source_file path from the supplied program
  file evidence.
- Include the exact documentation_file path.
- Preserve the distinction between the program source file and
  the documentation file being updated.
- Do not reuse a previous source_file path unless the new
  suggestion is supported by that same program file.
- Do not invent a source_file path.

Previously generated proposals:

""" + previous_context

    return prompt


def _build_alternative_prompt(
    base_prompt: str,
    target_suggestion: dict,
) -> str:
    target_json = json.dumps(
        target_suggestion,
        indent=2,
        ensure_ascii=False,
    )

    return base_prompt + f"""

====================================================
SELECTED ISSUE: GENERATE AN ALTERNATIVE
====================================================

The user explicitly selected one existing documentation
suggestion and requested another alternative for that
SAME documentation issue.

SELECTED ISSUE:
{target_json}

STRICT RULES:

1. Generate an alternative for this exact issue only.

2. Keep the same source_file path.

3. Keep the same documentation_file.

4. Keep the same existing_content anchor.

5. Keep the same related_code_component.

6. Do not generate suggestions for other documentation
   files, components, or unrelated issues.

7. Do not simply repeat the previous proposed_content.

8. Produce a materially different, useful alternative
   that addresses the same factual documentation problem.

9. Preserve accurate information from the existing
   documentation.

10. Every new factual statement must be supported by
    the supplied source evidence.

11. Do not modify, approve, reject, or overwrite the
    previous suggestion.

12. Return exactly ONE suggested_update.

13. If a genuinely different and evidence-supported
    alternative cannot be produced, return an empty
    suggested_updates array and explain why in limitations.

14. Do not change the documentation issue into a
    different issue merely to produce a result.

15. The new suggestion must include the same exact
    source_file path as the selected issue.

16. Never invent or substitute a source_file path.

The new proposal will be saved as a separate pending
suggestion with a new ID.

Return the normal required JSON response structure.
"""


def _request_gemini_generation(client, model: str, prompt: str):
    rate_limit_retries = 0

    while True:
        try:
            return client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            )

        except APIError as error:
            diagnostic = _safe_error_message(error)

            if _is_input_token_quota_error(error):
                logger.error(
                    "Gemini input-token-per-minute quota exceeded; "
                    "the same repository prompt will not be retried."
                )
                raise GeminiGenerationError(
                    "Gemini's input-token-per-minute quota was exceeded. "
                    "SynCode did not resend the same large repository prompt. "
                    "Reduce the repository context and retry after the quota "
                    "window resets. Details: "
                    f"{diagnostic}"
                ) from error

            if (
                _is_rate_limit_error(error)
                and rate_limit_retries < GEMINI_RATE_LIMIT_MAX_RETRIES
            ):
                delay = _retry_delay_seconds(error)

                if delay <= 0:
                    delay = GEMINI_RATE_LIMIT_DEFAULT_DELAY_SECONDS

                if delay > GEMINI_RATE_LIMIT_MAX_DELAY_SECONDS:
                    raise GeminiGenerationError(
                        "Gemini rate limit was reached. The provider requested "
                        f"a {delay:.1f}-second wait, which exceeds SynCode's "
                        "automatic retry limit. Please retry the analysis "
                        "after the quota window resets. Details: "
                        f"{diagnostic}"
                    ) from error

                rate_limit_retries += 1
                logger.warning(
                    "Gemini rate limit reached. Retrying once after %.2f "
                    "seconds (attempt %d/%d).",
                    delay,
                    rate_limit_retries,
                    GEMINI_RATE_LIMIT_MAX_RETRIES,
                )
                time.sleep(delay)
                continue

            logger.exception(
                "Gemini API error. Error type=%s, status=%s, code=%s",
                type(error).__name__,
                getattr(error, "status", None),
                getattr(error, "code", None),
            )

            if _is_rate_limit_error(error):
                raise GeminiGenerationError(
                    "Gemini quota/rate limit remained exhausted after "
                    "the automatic retry. Please wait for the quota window "
                    "to reset before analyzing this repository again. "
                    f"Details: {diagnostic}"
                ) from error

            raise GeminiGenerationError(
                f"Gemini API request failed: {diagnostic}"
            ) from error

        except (TimeoutError, ConnectionError, OSError) as error:
            diagnostic = _safe_error_message(error)
            logger.exception(
                "Gemini connection error. Error type=%s",
                type(error).__name__,
            )
            raise GeminiGenerationError(
                f"Gemini could not be reached: {diagnostic}"
            ) from error

        except Exception as error:
            diagnostic = _safe_error_message(error)
            logger.exception(
                "Unexpected Gemini generation error. Error type=%s",
                type(error).__name__,
            )
            raise GeminiGenerationError(
                f"Gemini generation failed "
                f"({type(error).__name__}): {diagnostic}"
            ) from error


def _get_response_metadata(response) -> dict:
    metadata = {
        "finish_reasons": [],
        "candidate_count": 0,
    }

    candidates = getattr(response, "candidates", None)
    if not candidates:
        return metadata

    metadata["candidate_count"] = len(candidates)

    for candidate in candidates:
        finish_reason = getattr(candidate, "finish_reason", None)
        if finish_reason is not None:
            metadata["finish_reasons"].append(str(finish_reason))

    return metadata


def _read_response_text(response) -> str:
    try:
        response_text = response.text
    except Exception as error:
        metadata = _get_response_metadata(response)
        logger.exception(
            "Could not read Gemini response. Candidate metadata=%s",
            metadata,
        )
        diagnostic = _safe_error_message(error)
        raise GeminiGenerationError(
            "Gemini returned an unreadable response: "
            f"{diagnostic}. Response metadata: {metadata}"
        ) from error

    if not isinstance(response_text, str) or not response_text.strip():
        metadata = _get_response_metadata(response)
        logger.error(
            "Gemini returned an empty response. Metadata=%s",
            metadata,
        )
        raise GeminiGenerationError(
            "Gemini returned an empty response. "
            f"Response metadata: {metadata}"
        )

    return response_text.strip()


def _parse_json_response(response_text: str) -> dict:
    try:
        result = json.loads(response_text)
    except json.JSONDecodeError as error:
        logger.error(
            "Gemini returned invalid JSON. Response length=%d, error=%s",
            len(response_text),
            error,
        )
        raise GeminiGenerationError(
            f"Gemini returned invalid JSON: {error}"
        ) from error

    if not isinstance(result, dict):
        raise GeminiGenerationError(
            "Gemini response must contain a JSON object."
        )

    return result


def generate_documentation_suggestions(
    code_changes: str,
    existing_documentation: str,
    previous_suggestions: list | None = None,
    target_suggestion: dict | None = None,
) -> dict:
    if not isinstance(code_changes, str):
        raise TypeError("Code changes must be a string")

    if not isinstance(existing_documentation, str):
        raise TypeError("Documentation must be a string")

    if not code_changes.strip():
        raise ValueError("Code changes cannot be empty")

    prepared_previous_suggestions = _prepare_previous_suggestions(
        previous_suggestions
    )

    prompt = _build_generation_prompt(
        code_changes=code_changes,
        existing_documentation=existing_documentation,
        previous_suggestions=prepared_previous_suggestions,
    )

    if target_suggestion is not None:
        if not isinstance(target_suggestion, dict):
            raise TypeError("Target suggestion must be a dictionary")

        prompt = _build_alternative_prompt(
            prompt,
            target_suggestion,
        )

    logger.info(
        "Starting Gemini documentation generation. Model=%s, "
        "code_context_chars=%d, documentation_chars=%d, "
        "previous_suggestions=%d, prompt_chars=%d",
        os.getenv("GEMINI_MODEL", "not configured"),
        len(code_changes),
        len(existing_documentation),
        len(prepared_previous_suggestions),
        len(prompt),
    )

    try:
        client = create_gemini_client()
        model = get_gemini_model()
    except Exception as error:
        diagnostic = _safe_error_message(error)
        logger.exception(
            "Could not initialize Gemini client. Error type=%s",
            type(error).__name__,
        )
        raise GeminiGenerationError(
            f"Gemini client initialization failed: {diagnostic}"
        ) from error

    response = _request_gemini_generation(
        client=client,
        model=model,
        prompt=prompt,
    )

    response_text = _read_response_text(response)
    result = _parse_json_response(response_text)

    try:
        expected_program_file_paths = _extract_expected_program_file_paths(
            code_changes
        )
        validated_result = validate_analysis_response(
            result,
            expected_program_file_paths=expected_program_file_paths,
        )
    except (TypeError, ValueError) as error:
        logger.exception("Gemini response failed schema validation.")
        raise GeminiGenerationError(
            "Gemini returned a malformed analysis response: "
            f"{error}"
        ) from error

    suggestion_count = len(validated_result["suggested_updates"])

    if suggestion_count == 0 and target_suggestion is None:
        logger.warning(
            "Gemini returned zero suggestions in the first pass. "
            "Skipping the duplicate full-repository completeness request."
        )

    logger.info(
        "Gemini documentation generation completed. "
        "Suggestions returned=%d, limitations=%d",
        suggestion_count,
        len(validated_result["limitations"]),
    )

    if suggestion_count == 0:
        logger.info(
            "Gemini completed the available analysis passes without "
            "producing an evidence-supported documentation suggestion."
        )

    return validated_result