"""Data models for the EGF SDK.

These dataclasses correspond to the JSON structures defined in EGF Spec Section 10.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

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

# =============================================================================
# Manifest Types (Spec Section 10.2)
# =============================================================================


@dataclass
class Source:
    """Source EDF metadata from manifest.source."""

    task_id: UUID
    content_hash: SHA256Hash
    created_at: UnixMillis
    max_grade: Grade

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "task_id": self.task_id,
            "content_hash": self.content_hash,
            "created_at": self.created_at,
            "max_grade": self.max_grade,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Source:
        """Create from dictionary."""
        return cls(
            task_id=data["task_id"],
            content_hash=data["content_hash"],
            created_at=data["created_at"],
            max_grade=data["max_grade"],
        )


@dataclass
class GradingConfig:
    """Grading configuration from manifest.grading_config."""

    description: str

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {"description": self.description}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GradingConfig:
        """Create from dictionary."""
        return cls(description=data["description"])


@dataclass
class Statistics:
    """Grading statistics from manifest.statistics."""

    submission_count: int
    graded_count: int
    total_llm_calls: int
    total_input_tokens: int
    total_output_tokens: int
    total_comparisons: int = 0  # Defaults to 0 for backwards compatibility

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        result: dict[str, Any] = {
            "submission_count": self.submission_count,
            "graded_count": self.graded_count,
            "total_llm_calls": self.total_llm_calls,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
        }
        # Only include if non-zero for backwards compatibility
        if self.total_comparisons > 0:
            result["total_comparisons"] = self.total_comparisons
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Statistics:
        """Create from dictionary."""
        return cls(
            submission_count=data["submission_count"],
            graded_count=data["graded_count"],
            total_llm_calls=data["total_llm_calls"],
            total_input_tokens=data["total_input_tokens"],
            total_output_tokens=data["total_output_tokens"],
            total_comparisons=data.get("total_comparisons", 0),  # Default to 0
        )


@dataclass
class Manifest:
    """Complete manifest.json structure."""

    egf_version: SemVer
    grading_id: UUID
    created_at: UnixMillis
    source: Source
    grading_config: GradingConfig
    statistics: Statistics
    content_hash: SHA256Hash

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "egf_version": self.egf_version,
            "grading_id": self.grading_id,
            "created_at": self.created_at,
            "source": self.source.to_dict(),
            "grading_config": self.grading_config.to_dict(),
            "statistics": self.statistics.to_dict(),
            "content_hash": self.content_hash,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Manifest:
        """Create from dictionary."""
        return cls(
            egf_version=data["egf_version"],
            grading_id=data["grading_id"],
            created_at=data["created_at"],
            source=Source.from_dict(data["source"]),
            grading_config=GradingConfig.from_dict(data["grading_config"]),
            statistics=Statistics.from_dict(data["statistics"]),
            content_hash=data["content_hash"],
        )


# =============================================================================
# LLM Call Types (Spec Section 10.3)
# =============================================================================


@dataclass
class LLMCallIndex:
    """llm_calls/_index.json structure."""

    call_ids: list[CallId]

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {"call_ids": self.call_ids}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMCallIndex:
        """Create from dictionary."""
        return cls(call_ids=data["call_ids"])


@dataclass
class LLMParameters:
    """LLM call parameters."""

    temperature: float
    max_tokens: int
    top_p: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        result: dict[str, Any] = {
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if self.top_p is not None:
            result["top_p"] = self.top_p
        result.update(self.extra)
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMParameters:
        """Create from dictionary."""
        known_keys = {"temperature", "max_tokens", "top_p"}
        extra = {k: v for k, v in data.items() if k not in known_keys}
        return cls(
            temperature=data["temperature"],
            max_tokens=data["max_tokens"],
            top_p=data.get("top_p"),
            extra=extra,
        )


@dataclass
class Message:
    """Chat message."""

    role: str  # "user" | "assistant"
    content: str

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {"role": self.role, "content": self.content}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Message:
        """Create from dictionary."""
        return cls(role=data["role"], content=data["content"])


@dataclass
class LLMInput:
    """LLM call input."""

    messages: list[Message]
    system: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        result: dict[str, Any] = {
            "messages": [m.to_dict() for m in self.messages],
        }
        if self.system is not None:
            result["system"] = self.system
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMInput:
        """Create from dictionary."""
        return cls(
            messages=[Message.from_dict(m) for m in data["messages"]],
            system=data.get("system"),
        )


@dataclass
class LLMOutput:
    """LLM call output."""

    content: str
    stop_reason: str

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {"content": self.content, "stop_reason": self.stop_reason}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMOutput:
        """Create from dictionary."""
        return cls(content=data["content"], stop_reason=data["stop_reason"])


@dataclass
class LLMUsage:
    """Token and latency usage."""

    input_tokens: int
    output_tokens: int
    latency_ms: int
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        result: dict[str, Any] = {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "latency_ms": self.latency_ms,
        }
        result.update(self.extra)
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMUsage:
        """Create from dictionary."""
        known_keys = {"input_tokens", "output_tokens", "latency_ms"}
        extra = {k: v for k, v in data.items() if k not in known_keys}
        return cls(
            input_tokens=data["input_tokens"],
            output_tokens=data["output_tokens"],
            latency_ms=data["latency_ms"],
            extra=extra,
        )


@dataclass
class LLMCall:
    """Complete LLM call record (llm_calls/{call_id}.json)."""

    call_id: CallId
    timestamp: UnixMillis
    model: str
    parameters: LLMParameters
    input: LLMInput
    output: LLMOutput
    usage: LLMUsage

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "call_id": self.call_id,
            "timestamp": self.timestamp,
            "model": self.model,
            "parameters": self.parameters.to_dict(),
            "input": self.input.to_dict(),
            "output": self.output.to_dict(),
            "usage": self.usage.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMCall:
        """Create from dictionary."""
        return cls(
            call_id=data["call_id"],
            timestamp=data["timestamp"],
            model=data["model"],
            parameters=LLMParameters.from_dict(data["parameters"]),
            input=LLMInput.from_dict(data["input"]),
            output=LLMOutput.from_dict(data["output"]),
            usage=LLMUsage.from_dict(data["usage"]),
        )


# =============================================================================
# Comparison Types (Spec Section 10.5)
# =============================================================================


@dataclass
class ComparisonIndex:
    """comparisons/_index.json structure."""

    comparison_ids: list[ComparisonId]

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {"comparison_ids": self.comparison_ids}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ComparisonIndex:
        """Create from dictionary."""
        return cls(comparison_ids=data["comparison_ids"])


@dataclass
class Comparison:
    """Pairwise comparison record (comparisons/{comparison_id}.json).

    A comparison represents a pairwise evaluation of two submissions
    (submission_a vs submission_b) to determine relative quality.
    """

    comparison_id: ComparisonId
    submission_a: SubmissionId
    submission_b: SubmissionId
    winner: str | None  # "a", "b", "tie", or None if undetermined
    call_ids: list[CallId]  # LLM calls that contributed to this comparison
    compared_at: UnixMillis
    confidence: Probability | None = None
    justification: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        result: dict[str, Any] = {
            "comparison_id": self.comparison_id,
            "submission_a": self.submission_a,
            "submission_b": self.submission_b,
            "winner": self.winner,
            "call_ids": self.call_ids,
            "compared_at": self.compared_at,
            "metadata": self.metadata,
        }
        if self.confidence is not None:
            result["confidence"] = self.confidence
        if self.justification is not None:
            result["justification"] = self.justification
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Comparison:
        """Create from dictionary."""
        return cls(
            comparison_id=data["comparison_id"],
            submission_a=data["submission_a"],
            submission_b=data["submission_b"],
            winner=data["winner"],
            call_ids=data["call_ids"],
            compared_at=data["compared_at"],
            confidence=data.get("confidence"),
            justification=data.get("justification"),
            metadata=data.get("metadata", {}),
        )


# =============================================================================
# Grade Types (Spec Section 10.6)
# =============================================================================


@dataclass
class GradeIndex:
    """grades/_index.json structure."""

    submission_ids: list[SubmissionId]
    failed_ids: list[SubmissionId]

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "submission_ids": self.submission_ids,
            "failed_ids": self.failed_ids,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GradeIndex:
        """Create from dictionary."""
        return cls(
            submission_ids=data["submission_ids"],
            failed_ids=data["failed_ids"],
        )


@dataclass
class GradeError:
    """Error information for failed grades."""

    code: str
    message: str
    fatal: bool

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "code": self.code,
            "message": self.message,
            "fatal": self.fatal,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GradeError:
        """Create from dictionary."""
        return cls(
            code=data["code"],
            message=data["message"],
            fatal=data["fatal"],
        )


@dataclass
class GradeResult:
    """Successful grade result (grades/{submission_id}.json)."""

    submission_id: SubmissionId
    grade: Grade
    grade_distribution: ProbabilityDistribution
    call_ids: list[CallId]
    graded_at: UnixMillis
    confidence: Probability | None = None
    justification: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    comparison_ids: list[ComparisonId] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        result: dict[str, Any] = {
            "submission_id": self.submission_id,
            "grade": self.grade,
            "grade_distribution": self.grade_distribution,
            "call_ids": self.call_ids,
            "graded_at": self.graded_at,
            "metadata": self.metadata,
        }
        if self.confidence is not None:
            result["confidence"] = self.confidence
        if self.justification is not None:
            result["justification"] = self.justification
        # Only include if non-empty for backwards compatibility
        if self.comparison_ids:
            result["comparison_ids"] = self.comparison_ids
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GradeResult:
        """Create from dictionary."""
        return cls(
            submission_id=data["submission_id"],
            grade=data["grade"],
            grade_distribution=data["grade_distribution"],
            call_ids=data["call_ids"],
            graded_at=data["graded_at"],
            confidence=data.get("confidence"),
            justification=data.get("justification"),
            metadata=data.get("metadata", {}),
            comparison_ids=data.get("comparison_ids", []),
        )


@dataclass
class FailedGradeResult:
    """Failed grade result with error info."""

    submission_id: SubmissionId
    call_ids: list[CallId]
    error: GradeError
    metadata: dict[str, Any] = field(default_factory=dict)
    comparison_ids: list[ComparisonId] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        result: dict[str, Any] = {
            "submission_id": self.submission_id,
            "grade": None,
            "confidence": None,
            "grade_distribution": None,
            "justification": None,
            "call_ids": self.call_ids,
            "graded_at": None,
            "error": self.error.to_dict(),
            "metadata": self.metadata,
        }
        # Only include if non-empty for backwards compatibility
        if self.comparison_ids:
            result["comparison_ids"] = self.comparison_ids
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FailedGradeResult:
        """Create from dictionary."""
        return cls(
            submission_id=data["submission_id"],
            call_ids=data["call_ids"],
            error=GradeError.from_dict(data["error"]),
            metadata=data.get("metadata", {}),
            comparison_ids=data.get("comparison_ids", []),
        )

    @classmethod
    def is_failed(cls, data: dict[str, Any]) -> bool:
        """Check if a grade dict represents a failed grade."""
        return data.get("grade") is None and "error" in data
