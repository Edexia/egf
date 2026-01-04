"""Validation logic for EGF files.

Implements validation rules from EGF Spec Section 6.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING
from zipfile import ZipFile

from edf import EDF as SourceEDF  # noqa: N811

from egf.models import (
    Comparison,
    ComparisonIndex,
    FailedGradeResult,
    GradeIndex,
    GradeResult,
    LLMCallIndex,
    Manifest,
)

if TYPE_CHECKING:
    from egf.core import EGF

# Tolerance for distribution sum validation (Spec Section 6.3)
DISTRIBUTION_SUM_TOLERANCE = 0.0001


def validate_structure(zipfile: ZipFile) -> list[str]:
    """Validate required files exist (Spec Section 6.1).

    Checks:
    - manifest.json exists and is valid JSON
    - llm_calls/_index.json exists and is valid JSON
    - grades/_index.json exists and is valid JSON
    - For each ID in llm_calls/_index.json, llm_calls/{id}.json exists
    - For each ID in grades/_index.json (both lists), grades/{id}.json exists

    Args:
        zipfile: Open ZipFile object containing the EGF archive.

    Returns:
        List of error messages (empty if valid).
    """
    errors: list[str] = []
    namelist = set(zipfile.namelist())

    # Required files
    required = ["manifest.json", "llm_calls/_index.json", "grades/_index.json"]
    for path in required:
        if path not in namelist:
            errors.append(f"Missing required file: {path}")
        else:
            # Validate JSON parsing
            try:
                json.loads(zipfile.read(path))
            except json.JSONDecodeError as e:
                errors.append(f"Invalid JSON in {path}: {e}")

    # If we can't read the indexes, stop here
    if errors:
        return errors

    # LLM call files
    try:
        llm_index = json.loads(zipfile.read("llm_calls/_index.json"))
        for call_id in llm_index.get("call_ids", []):
            path = f"llm_calls/{call_id}.json"
            if path not in namelist:
                errors.append(f"Missing LLM call file: {path}")
            else:
                try:
                    json.loads(zipfile.read(path))
                except json.JSONDecodeError as e:
                    errors.append(f"Invalid JSON in {path}: {e}")
    except (json.JSONDecodeError, KeyError):  # pragma: no cover
        pass  # Already reported above

    # Grade files
    try:
        grade_index = json.loads(zipfile.read("grades/_index.json"))
        all_ids = grade_index.get("submission_ids", []) + grade_index.get("failed_ids", [])
        for sub_id in all_ids:
            path = f"grades/{sub_id}.json"
            if path not in namelist:
                errors.append(f"Missing grade file: {path}")
            else:
                try:
                    json.loads(zipfile.read(path))
                except json.JSONDecodeError as e:
                    errors.append(f"Invalid JSON in {path}: {e}")
    except (json.JSONDecodeError, KeyError):  # pragma: no cover
        pass  # Already reported above

    # Comparison files (optional - backwards compatible)
    if "comparisons/_index.json" in namelist:
        try:
            comp_index = json.loads(zipfile.read("comparisons/_index.json"))
            for comp_id in comp_index.get("comparison_ids", []):
                path = f"comparisons/{comp_id}.json"
                if path not in namelist:
                    errors.append(f"Missing comparison file: {path}")
                else:
                    try:
                        json.loads(zipfile.read(path))
                    except json.JSONDecodeError as e:
                        errors.append(f"Invalid JSON in {path}: {e}")
        except json.JSONDecodeError as e:
            errors.append(f"Invalid JSON in comparisons/_index.json: {e}")

    return errors


def validate_consistency(
    manifest: Manifest,
    call_index: LLMCallIndex,
    grade_index: GradeIndex,
    grades: list[GradeResult | FailedGradeResult],
    comparison_index: ComparisonIndex | None = None,
    comparisons: list[Comparison] | None = None,
) -> list[str]:
    """Validate cross-file consistency (Spec Section 6.2).

    Checks:
    - len(call_ids) in llm_calls/_index.json == total_llm_calls in manifest
    - len(submission_ids) + len(failed_ids) == submission_count in manifest
    - len(submission_ids) == graded_count in manifest
    - All call_ids referenced in grades exist in llm_calls/_index.json
    - Each grade is in [0, max_grade] (or null for failed)
    - len(comparison_ids) == total_comparisons in manifest (if comparisons present)
    - All call_ids referenced in comparisons exist in llm_calls/_index.json
    - All comparison_ids referenced in grades exist in comparisons/_index.json

    Args:
        manifest: Parsed manifest data.
        call_index: Parsed LLM call index.
        grade_index: Parsed grade index.
        grades: List of all grade results.
        comparison_index: Parsed comparison index (optional).
        comparisons: List of all comparisons (optional).

    Returns:
        List of error messages (empty if valid).
    """
    errors: list[str] = []

    # Call count consistency
    if len(call_index.call_ids) != manifest.statistics.total_llm_calls:
        errors.append(
            f"LLM call count mismatch: index has {len(call_index.call_ids)}, "
            f"manifest says {manifest.statistics.total_llm_calls}"
        )

    # Submission count consistency
    total_subs = len(grade_index.submission_ids) + len(grade_index.failed_ids)
    if total_subs != manifest.statistics.submission_count:
        errors.append(
            f"Submission count mismatch: index has {total_subs}, "
            f"manifest says {manifest.statistics.submission_count}"
        )

    # Graded count
    if len(grade_index.submission_ids) != manifest.statistics.graded_count:
        errors.append(
            f"Graded count mismatch: {len(grade_index.submission_ids)} successful, "
            f"manifest says {manifest.statistics.graded_count}"
        )

    # Call ID references in grades
    valid_call_ids = set(call_index.call_ids)
    for grade in grades:
        for call_id in grade.call_ids:
            if call_id not in valid_call_ids:
                errors.append(
                    f"Grade {grade.submission_id} references unknown call_id: {call_id}"
                )

    # Grade range validation
    max_grade = manifest.source.max_grade
    for grade in grades:
        if isinstance(grade, GradeResult) and not (0 <= grade.grade <= max_grade):
            errors.append(
                f"Grade {grade.submission_id} has invalid grade {grade.grade}, "
                f"must be in [0, {max_grade}]"
            )

    # Comparison count consistency
    comp_ids = comparison_index.comparison_ids if comparison_index else []
    if len(comp_ids) != manifest.statistics.total_comparisons:
        errors.append(
            f"Comparison count mismatch: index has {len(comp_ids)}, "
            f"manifest says {manifest.statistics.total_comparisons}"
        )

    # Comparison call_id references
    if comparisons:
        for comp in comparisons:
            for call_id in comp.call_ids:
                if call_id not in valid_call_ids:
                    errors.append(
                        f"Comparison {comp.comparison_id} references "
                        f"unknown call_id: {call_id}"
                    )

    # Grade comparison_id references
    valid_comp_ids = set(comp_ids)
    for grade in grades:
        for comp_id in grade.comparison_ids:
            if comp_id not in valid_comp_ids:
                errors.append(
                    f"Grade {grade.submission_id} references "
                    f"unknown comparison_id: {comp_id}"
                )

    return errors


def validate_grade_distribution(
    distribution: list[float],
    max_grade: int,
    submission_id: str,
) -> list[str]:
    """Validate a single grade distribution (Spec Section 6.3).

    Checks:
    - Length == max_grade + 1
    - All values non-negative
    - Sum == 1.0 (within tolerance)

    Args:
        distribution: Array of probability values.
        max_grade: Maximum grade value.
        submission_id: ID for error messages.

    Returns:
        List of error messages (empty if valid).
    """
    errors: list[str] = []
    expected_len = max_grade + 1

    if len(distribution) != expected_len:
        errors.append(
            f"Grade {submission_id}: distribution has {len(distribution)} values, "
            f"expected {expected_len}"
        )
        return errors  # Can't validate further

    for i, val in enumerate(distribution):
        if val < 0:
            errors.append(
                f"Grade {submission_id}: negative probability {val} at index {i}"
            )

    total = sum(distribution)
    if abs(total - 1.0) > DISTRIBUTION_SUM_TOLERANCE:
        errors.append(
            f"Grade {submission_id}: distribution sums to {total}, expected 1.0"
        )

    return errors


def validate_all_distributions(
    grades: list[GradeResult],
    max_grade: int,
) -> list[str]:
    """Validate all grade distributions.

    Args:
        grades: List of successful grade results.
        max_grade: Maximum grade value.

    Returns:
        List of error messages (empty if valid).
    """
    errors: list[str] = []
    for grade in grades:
        errors.extend(
            validate_grade_distribution(
                grade.grade_distribution,
                max_grade,
                grade.submission_id,
            )
        )
    return errors


def validate_against_edf(egf: EGF, edf_path: str | Path) -> list[str]:
    """Validate EGF against its source EDF (Spec Section 6.4).

    Checks:
    - source.task_id matches EDF task_id
    - source.content_hash matches EDF content_hash
    - source.created_at matches EDF created_at
    - source.max_grade matches EDF max_grade
    - All submission_ids in EGF exist in EDF

    Args:
        egf: EGF object to validate.
        edf_path: Path to source EDF file.

    Returns:
        List of error messages (empty if valid).
    """
    errors: list[str] = []
    edf_path = Path(edf_path)

    if not edf_path.exists():
        errors.append(f"Source EDF not found: {edf_path}")
        return errors

    try:
        with SourceEDF.open(edf_path) as edf:
            # Check metadata
            if egf.source.task_id != edf.task_id:
                errors.append(
                    f"task_id mismatch: EGF has {egf.source.task_id}, "
                    f"EDF has {edf.task_id}"
                )

            if egf.source.content_hash != edf.content_hash:
                errors.append(
                    f"content_hash mismatch: EGF has {egf.source.content_hash}, "
                    f"EDF has {edf.content_hash}"
                )

            if egf.source.created_at != edf.created_at:
                errors.append(
                    f"created_at mismatch: EGF has {egf.source.created_at}, "
                    f"EDF has {edf.created_at}"
                )

            if egf.source.max_grade != edf.max_grade:
                errors.append(
                    f"max_grade mismatch: EGF has {egf.source.max_grade}, "
                    f"EDF has {edf.max_grade}"
                )

            # Check submission IDs
            edf_ids = set(edf.submission_ids)
            for sub_id in egf.submission_ids:
                if sub_id not in edf_ids:
                    errors.append(f"Submission {sub_id} not found in source EDF")

    except Exception as e:
        errors.append(f"Error reading source EDF: {e}")

    return errors
