"""EGF SDK - SDK and CLI for Edexia Grading File (.egf) format.

This package provides tools for creating, reading, validating, and viewing
EGF files, which store the results of LLM-based grading runs against
Edexia Data Format (EDF) packages.

Example usage:
    # Create a new EGF
    from egf import EGF

    egf = EGF(
        source_task_id="550e8400-...",
        source_content_hash="sha256:...",
        source_created_at=1736856000000,
        max_grade=20,
        grading_description="Grading with Claude Sonnet",
    )

    egf.add_llm_call(
        call_id="call_001",
        timestamp=1736942400000,
        model="claude-sonnet-4-20250514",
        temperature=0.0,
        max_tokens=4096,
        messages=[{"role": "user", "content": "Grade this..."}],
        output_content="Grade: 15...",
        stop_reason="end_turn",
        input_tokens=2500,
        output_tokens=750,
        latency_ms=3200,
    )

    egf.add_grade_result(
        submission_id="student_a",
        grade=15,
        grade_distribution=[0.0] * 14 + [0.1, 0.6, 0.2, 0.1, 0, 0, 0],
        call_ids=["call_001"],
        graded_at=1736942403200,
    )

    egf.save("grading.egf")

    # Read an existing EGF
    with EGF.open("grading.egf") as egf:
        for grade in egf.successful_grades:
            print(f"{grade.submission_id}: {grade.grade}")

    # Create from EDF reference
    egf = EGF.reference_edf("task.edf", "Grading description")
"""

from egf.core import EGF, EPHEMERAL_GRADING_ID
from egf.exceptions import (
    EGFConsistencyError,
    EGFError,
    EGFStructureError,
    EGFValidationError,
)
from egf.models import (
    Comparison,
    ComparisonIndex,
    FailedGradeResult,
    GradeError,
    GradeIndex,
    GradeResult,
    GradingConfig,
    LLMCall,
    LLMCallIndex,
    LLMInput,
    LLMOutput,
    LLMParameters,
    LLMUsage,
    Manifest,
    Message,
    Source,
    Statistics,
)
from egf.types import (
    UUID,
    CallId,
    ComparisonId,
    Grade,
    Probability,
    ProbabilityDistribution,
    SemVer,
    SHA256Hash,
    SubmissionId,
    UnixMillis,
)

__version__ = "0.4.0"
EGF_VERSION = "1.0.0"

__all__ = [
    # Main class
    "EGF",
    # Exceptions
    "EGFError",
    "EGFValidationError",
    "EGFStructureError",
    "EGFConsistencyError",
    # Models
    "Manifest",
    "Source",
    "GradingConfig",
    "Statistics",
    "LLMCall",
    "LLMCallIndex",
    "LLMParameters",
    "LLMInput",
    "LLMOutput",
    "LLMUsage",
    "Message",
    "GradeResult",
    "FailedGradeResult",
    "GradeError",
    "GradeIndex",
    "Comparison",
    "ComparisonIndex",
    # Types
    "UUID",
    "UnixMillis",
    "SHA256Hash",
    "SemVer",
    "CallId",
    "SubmissionId",
    "ComparisonId",
    "Probability",
    "Grade",
    "ProbabilityDistribution",
    # Constants
    "__version__",
    "EGF_VERSION",
    "EPHEMERAL_GRADING_ID",
]
