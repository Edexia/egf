"""Main EGF class for reading, writing, and validating EGF files."""

from __future__ import annotations

import json
import time
import uuid
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from edf import EDF as SourceEDF  # noqa: N811

from egf.exceptions import EGFStructureError, EGFValidationError
from egf.hash import compute_content_hash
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
from egf.validation import (
    validate_all_distributions,
    validate_consistency,
    validate_structure,
)


# Sentinel UUID for ephemeral EGFs (loaded from unzipped directories)
EPHEMERAL_GRADING_ID = "00000000-0000-0000-0000-000000000000"


class EGF:
    """Main class for creating, reading, and validating EGF files.

    Usage for creating:
        egf = EGF(
            source_task_id="550e8400-...",
            source_content_hash="sha256:...",
            source_created_at=1736856000000,
            max_grade=20,
            grading_description="Consensus grading with Claude..."
        )
        egf.add_llm_call(...)
        egf.add_grade_result(...)
        egf.save("grading.egf")

    Usage for reading:
        with EGF.open("grading.egf") as egf:
            print(egf.grading_id)
            for grade in egf.grades:
                print(grade.submission_id, grade.grade)

    Usage for EDF integration:
        egf = EGF.reference_edf("task.edf", "My grading description")
        # Now egf.source is populated from the EDF
    """

    def __init__(
        self,
        source_task_id: str,
        source_content_hash: str,
        source_created_at: int,
        max_grade: int,
        grading_description: str,
        grading_id: str | None = None,
        egf_version: str = "1.0.0",
    ) -> None:
        """Initialize a new EGF for writing.

        Args:
            source_task_id: task_id from source EDF.
            source_content_hash: content_hash from source EDF.
            source_created_at: created_at from source EDF.
            max_grade: Maximum grade from source EDF.
            grading_description: Human-readable grading config description.
            grading_id: UUID for this grading run (auto-generated if None).
            egf_version: EGF format version.
        """
        self._egf_version = egf_version
        self._grading_id = grading_id or str(uuid.uuid4())
        self._created_at: int | None = None
        self._content_hash: str | None = None

        self._source = Source(
            task_id=source_task_id,
            content_hash=source_content_hash,
            created_at=source_created_at,
            max_grade=max_grade,
        )
        self._grading_config = GradingConfig(description=grading_description)

        self._llm_calls: dict[str, LLMCall] = {}
        self._comparisons: dict[str, Comparison] = {}
        self._grades: dict[str, GradeResult | FailedGradeResult] = {}

        self._zipfile: ZipFile | None = None
        self._is_read_mode = False

    @classmethod
    def open(cls, path: str | Path, validate: bool = True) -> EGF:
        """Open an existing EGF file.

        Args:
            path: Path to .egf file.
            validate: Whether to validate on open.

        Returns:
            EGF instance with loaded data.

        Raises:
            EGFValidationError: If validation fails.
            EGFStructureError: If required files are missing.
            FileNotFoundError: If file doesn't exist.
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"EGF file not found: {path}")

        zf = ZipFile(path, "r")

        # Always validate structure - can't load data without valid structure
        structure_errors = validate_structure(zf)
        if structure_errors:
            zf.close()
            raise EGFStructureError(
                f"Invalid EGF structure: {'; '.join(structure_errors)}"
            )

        # Load manifest
        manifest_data = json.loads(zf.read("manifest.json"))
        manifest = Manifest.from_dict(manifest_data)

        # Create instance
        instance = cls(
            source_task_id=manifest.source.task_id,
            source_content_hash=manifest.source.content_hash,
            source_created_at=manifest.source.created_at,
            max_grade=manifest.source.max_grade,
            grading_description=manifest.grading_config.description,
            grading_id=manifest.grading_id,
            egf_version=manifest.egf_version,
        )
        instance._created_at = manifest.created_at
        instance._content_hash = manifest.content_hash
        instance._zipfile = zf
        instance._is_read_mode = True

        # Load LLM calls
        call_index_data = json.loads(zf.read("llm_calls/_index.json"))
        for call_id in call_index_data.get("call_ids", []):
            call_data = json.loads(zf.read(f"llm_calls/{call_id}.json"))
            instance._llm_calls[call_id] = LLMCall.from_dict(call_data)

        # Load grades
        grade_index_data = json.loads(zf.read("grades/_index.json"))
        all_ids = grade_index_data.get("submission_ids", []) + grade_index_data.get(
            "failed_ids", []
        )
        for sub_id in all_ids:
            grade_data = json.loads(zf.read(f"grades/{sub_id}.json"))
            if FailedGradeResult.is_failed(grade_data):
                instance._grades[sub_id] = FailedGradeResult.from_dict(grade_data)
            else:
                instance._grades[sub_id] = GradeResult.from_dict(grade_data)

        # Load comparisons (backwards compatible - folder may not exist)
        if "comparisons/_index.json" in zf.namelist():
            comp_index_data = json.loads(zf.read("comparisons/_index.json"))
            for comp_id in comp_index_data.get("comparison_ids", []):
                comp_data = json.loads(zf.read(f"comparisons/{comp_id}.json"))
                instance._comparisons[comp_id] = Comparison.from_dict(comp_data)

        # Full validation
        if validate:
            errors = instance.validate()
            if errors:
                zf.close()
                raise EGFValidationError(errors)

        return instance

    @classmethod
    def reference_edf(
        cls,
        edf_path: str | Path,
        grading_description: str = "",
    ) -> EGF:
        """Create a new EGF with source metadata extracted from an EDF file.

        Args:
            edf_path: Path to source .edf file.
            grading_description: Description of the grading approach.

        Returns:
            New EGF instance with source pre-populated.

        Raises:
            FileNotFoundError: If EDF file doesn't exist.
            ValueError: If EDF is invalid.
        """
        edf_path = Path(edf_path)
        if not edf_path.exists():
            raise FileNotFoundError(f"EDF file not found: {edf_path}")

        with SourceEDF.open(edf_path) as edf:
            return cls(
                source_task_id=edf.task_id,
                source_content_hash=edf.content_hash,
                source_created_at=edf.created_at,
                max_grade=edf.max_grade,
                grading_description=grading_description,
            )

    @classmethod
    def from_directory(
        cls,
        path: str | Path,
        dangerously_load_unzipped_egf: bool = False,
    ) -> EGF:
        """Load an EGF from an unzipped directory.

        Creates an ephemeral EGF with a sentinel grading_id.
        The EGF cannot be traced back to any versioned source.
        Useful for development and testing.

        Args:
            path: Path to unzipped EGF directory (containing manifest.json).
            dangerously_load_unzipped_egf: Must be True to acknowledge risks.

        Returns:
            An ephemeral EGF instance.

        Raises:
            ValueError: If dangerously_load_unzipped_egf is not True.
            EGFStructureError: If directory structure is invalid.
        """
        if not dangerously_load_unzipped_egf:
            raise ValueError(
                "Loading unzipped EGFs bypasses integrity checks and versioning. "
                "Set dangerously_load_unzipped_egf=True to proceed."
            )

        path = Path(path)
        if not path.is_dir():
            raise EGFStructureError(f"Not a directory: {path}")

        # Check required files
        manifest_path = path / "manifest.json"
        if not manifest_path.exists():
            raise EGFStructureError(f"Missing manifest.json in {path}")

        llm_index_path = path / "llm_calls" / "_index.json"
        if not llm_index_path.exists():
            raise EGFStructureError(f"Missing llm_calls/_index.json in {path}")

        grades_index_path = path / "grades" / "_index.json"
        if not grades_index_path.exists():
            raise EGFStructureError(f"Missing grades/_index.json in {path}")

        # Load manifest
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest = Manifest.from_dict(manifest_data)

        # Create ephemeral instance
        instance = cls(
            source_task_id=manifest.source.task_id,
            source_content_hash=manifest.source.content_hash,
            source_created_at=manifest.source.created_at,
            max_grade=manifest.source.max_grade,
            grading_description=manifest.grading_config.description,
            grading_id=EPHEMERAL_GRADING_ID,
            egf_version=manifest.egf_version,
        )
        instance._created_at = None  # Ephemeral EGFs have no created_at
        instance._content_hash = None  # No hash for ephemeral EGFs
        instance._is_read_mode = True

        # Load LLM calls
        call_index_data = json.loads(llm_index_path.read_text(encoding="utf-8"))
        for call_id in call_index_data.get("call_ids", []):
            call_path = path / "llm_calls" / f"{call_id}.json"
            if not call_path.exists():
                raise EGFStructureError(f"Missing llm_calls/{call_id}.json in {path}")
            call_data = json.loads(call_path.read_text(encoding="utf-8"))
            instance._llm_calls[call_id] = LLMCall.from_dict(call_data)

        # Load grades
        grade_index_data = json.loads(grades_index_path.read_text(encoding="utf-8"))
        all_ids = grade_index_data.get("submission_ids", []) + grade_index_data.get(
            "failed_ids", []
        )
        for sub_id in all_ids:
            grade_path = path / "grades" / f"{sub_id}.json"
            if not grade_path.exists():
                raise EGFStructureError(f"Missing grades/{sub_id}.json in {path}")
            grade_data = json.loads(grade_path.read_text(encoding="utf-8"))
            if FailedGradeResult.is_failed(grade_data):
                instance._grades[sub_id] = FailedGradeResult.from_dict(grade_data)
            else:
                instance._grades[sub_id] = GradeResult.from_dict(grade_data)

        # Load comparisons (backwards compatible - folder may not exist)
        comp_index_path = path / "comparisons" / "_index.json"
        if comp_index_path.exists():
            comp_index_data = json.loads(comp_index_path.read_text(encoding="utf-8"))
            for comp_id in comp_index_data.get("comparison_ids", []):
                comp_path = path / "comparisons" / f"{comp_id}.json"
                if not comp_path.exists():
                    raise EGFStructureError(
                        f"Missing comparisons/{comp_id}.json in {path}"
                    )
                comp_data = json.loads(comp_path.read_text(encoding="utf-8"))
                instance._comparisons[comp_id] = Comparison.from_dict(comp_data)

        return instance

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def egf_version(self) -> str:
        """EGF format version."""
        return self._egf_version

    @property
    def grading_id(self) -> str:
        """UUID for this grading run."""
        return self._grading_id

    @property
    def created_at(self) -> int | None:
        """Unix millisecond timestamp when grading completed (None until saved)."""
        return self._created_at

    @property
    def content_hash(self) -> str | None:
        """SHA-256 content hash (None until saved)."""
        return self._content_hash

    @property
    def source(self) -> Source:
        """Source EDF metadata."""
        return self._source

    @property
    def grading_config(self) -> GradingConfig:
        """Grading configuration."""
        return self._grading_config

    @property
    def max_grade(self) -> int:
        """Maximum grade value from source EDF."""
        return self._source.max_grade

    @property
    def statistics(self) -> Statistics:
        """Computed grading statistics."""
        successful = [g for g in self._grades.values() if isinstance(g, GradeResult)]

        total_input_tokens = sum(c.usage.input_tokens for c in self._llm_calls.values())
        total_output_tokens = sum(
            c.usage.output_tokens for c in self._llm_calls.values()
        )

        return Statistics(
            submission_count=len(self._grades),
            graded_count=len(successful),
            total_llm_calls=len(self._llm_calls),
            total_input_tokens=total_input_tokens,
            total_output_tokens=total_output_tokens,
            total_comparisons=len(self._comparisons),
        )

    @property
    def llm_calls(self) -> list[LLMCall]:
        """All LLM calls."""
        return list(self._llm_calls.values())

    @property
    def call_ids(self) -> list[str]:
        """All LLM call IDs."""
        return list(self._llm_calls.keys())

    @property
    def comparisons(self) -> list[Comparison]:
        """All comparisons."""
        return list(self._comparisons.values())

    @property
    def comparison_ids(self) -> list[str]:
        """All comparison IDs."""
        return list(self._comparisons.keys())

    @property
    def grades(self) -> list[GradeResult | FailedGradeResult]:
        """All grade results (successful and failed)."""
        return list(self._grades.values())

    @property
    def successful_grades(self) -> list[GradeResult]:
        """Successfully graded submissions."""
        return [g for g in self._grades.values() if isinstance(g, GradeResult)]

    @property
    def failed_grades(self) -> list[FailedGradeResult]:
        """Failed grading attempts."""
        return [g for g in self._grades.values() if isinstance(g, FailedGradeResult)]

    @property
    def submission_ids(self) -> list[str]:
        """All submission IDs."""
        return list(self._grades.keys())

    @property
    def is_ephemeral(self) -> bool:
        """True if this EGF was loaded from an unzipped directory."""
        return self._grading_id == EPHEMERAL_GRADING_ID

    # =========================================================================
    # Add Methods
    # =========================================================================

    def add_llm_call(
        self,
        call_id: str,
        timestamp: int,
        model: str,
        temperature: float,
        max_tokens: int,
        messages: list[dict[str, str]],
        output_content: str,
        stop_reason: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: int,
        *,
        system: str | None = None,
        top_p: float | None = None,
        extra_params: dict[str, Any] | None = None,
        extra_usage: dict[str, Any] | None = None,
    ) -> EGF:
        """Add an LLM call record.

        Args:
            call_id: Unique identifier for this call.
            timestamp: Unix millisecond timestamp when call was initiated.
            model: Full model identifier string.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens in response.
            messages: List of message dicts with 'role' and 'content'.
            output_content: Complete response text.
            stop_reason: Why generation stopped.
            input_tokens: Tokens in the input.
            output_tokens: Tokens in the output.
            latency_ms: Round-trip time in milliseconds.
            system: Optional system prompt.
            top_p: Optional nucleus sampling parameter.
            extra_params: Additional provider-specific parameters.
            extra_usage: Additional provider-specific usage metrics.

        Returns:
            self for chaining.

        Raises:
            ValueError: If call_id already exists.
        """
        if call_id in self._llm_calls:
            raise ValueError(f"Call ID already exists: {call_id}")

        call = LLMCall(
            call_id=call_id,
            timestamp=timestamp,
            model=model,
            parameters=LLMParameters(
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p,
                extra=extra_params or {},
            ),
            input=LLMInput(
                messages=[Message(role=m["role"], content=m["content"]) for m in messages],
                system=system,
            ),
            output=LLMOutput(
                content=output_content,
                stop_reason=stop_reason,
            ),
            usage=LLMUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
                extra=extra_usage or {},
            ),
        )
        self._llm_calls[call_id] = call
        return self

    def add_comparison(
        self,
        comparison_id: str,
        submission_a: str,
        submission_b: str,
        winner: str | None,
        call_ids: list[str],
        compared_at: int,
        *,
        confidence: float | None = None,
        justification: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> EGF:
        """Add a pairwise comparison record.

        Args:
            comparison_id: Unique identifier for this comparison.
            submission_a: First submission ID in the comparison.
            submission_b: Second submission ID in the comparison.
            winner: "a", "b", "tie", or None if undetermined.
            call_ids: LLM call IDs that contributed to this comparison.
            compared_at: Unix millisecond timestamp when comparison completed.
            confidence: Optional confidence score in [0, 1].
            justification: Optional human-readable explanation.
            metadata: Optional comparison-specific metadata.

        Returns:
            self for chaining.

        Raises:
            ValueError: If comparison_id already exists or winner is invalid.
        """
        if comparison_id in self._comparisons:
            raise ValueError(f"Comparison ID already exists: {comparison_id}")

        if winner is not None and winner not in ("a", "b", "tie"):
            raise ValueError(
                f"Invalid winner value: {winner}. Must be 'a', 'b', 'tie', or None"
            )

        comparison = Comparison(
            comparison_id=comparison_id,
            submission_a=submission_a,
            submission_b=submission_b,
            winner=winner,
            call_ids=call_ids,
            compared_at=compared_at,
            confidence=confidence,
            justification=justification,
            metadata=metadata or {},
        )
        self._comparisons[comparison_id] = comparison
        return self

    def add_grade_result(
        self,
        submission_id: str,
        grade: int,
        grade_distribution: list[float],
        call_ids: list[str],
        graded_at: int,
        *,
        confidence: float | None = None,
        justification: str | None = None,
        metadata: dict[str, Any] | None = None,
        comparison_ids: list[str] | None = None,
    ) -> EGF:
        """Add a successful grade result.

        Args:
            submission_id: Unique submission identifier.
            grade: The final grade (integer in [0, max_grade]).
            grade_distribution: Probability distribution of length max_grade + 1.
            call_ids: LLM call IDs that contributed to this grade.
            graded_at: Unix millisecond timestamp when grading completed.
            confidence: Optional confidence score in [0, 1].
            justification: Optional human-readable explanation.
            metadata: Optional strategy-specific metadata.
            comparison_ids: Optional comparison IDs that contributed to this grade.

        Returns:
            self for chaining.

        Raises:
            ValueError: If submission_id already exists.
        """
        if submission_id in self._grades:
            raise ValueError(f"Submission ID already exists: {submission_id}")

        result = GradeResult(
            submission_id=submission_id,
            grade=grade,
            grade_distribution=grade_distribution,
            call_ids=call_ids,
            graded_at=graded_at,
            confidence=confidence,
            justification=justification,
            metadata=metadata or {},
            comparison_ids=comparison_ids or [],
        )
        self._grades[submission_id] = result
        return self

    def add_failed_grade(
        self,
        submission_id: str,
        call_ids: list[str],
        error_code: str,
        error_message: str,
        fatal: bool = True,
        *,
        metadata: dict[str, Any] | None = None,
        comparison_ids: list[str] | None = None,
    ) -> EGF:
        """Add a failed grade result.

        Args:
            submission_id: Unique submission identifier.
            call_ids: LLM call IDs attempted before failure.
            error_code: Machine-readable error code.
            error_message: Human-readable error description.
            fatal: Whether the error is recoverable.
            metadata: Optional metadata.
            comparison_ids: Optional comparison IDs attempted before failure.

        Returns:
            self for chaining.

        Raises:
            ValueError: If submission_id already exists.
        """
        if submission_id in self._grades:
            raise ValueError(f"Submission ID already exists: {submission_id}")

        result = FailedGradeResult(
            submission_id=submission_id,
            call_ids=call_ids,
            error=GradeError(
                code=error_code,
                message=error_message,
                fatal=fatal,
            ),
            metadata=metadata or {},
            comparison_ids=comparison_ids or [],
        )
        self._grades[submission_id] = result
        return self

    # =========================================================================
    # Accessor Methods
    # =========================================================================

    def get_llm_call(self, call_id: str) -> LLMCall:
        """Get LLM call by ID.

        Args:
            call_id: The call identifier.

        Returns:
            The LLMCall object.

        Raises:
            KeyError: If call_id not found.
        """
        if call_id not in self._llm_calls:
            raise KeyError(f"LLM call not found: {call_id}")
        return self._llm_calls[call_id]

    def get_comparison(self, comparison_id: str) -> Comparison:
        """Get comparison by ID.

        Args:
            comparison_id: The comparison identifier.

        Returns:
            The Comparison object.

        Raises:
            KeyError: If comparison_id not found.
        """
        if comparison_id not in self._comparisons:
            raise KeyError(f"Comparison not found: {comparison_id}")
        return self._comparisons[comparison_id]

    def get_grade(self, submission_id: str) -> GradeResult | FailedGradeResult:
        """Get grade result by submission ID.

        Args:
            submission_id: The submission identifier.

        Returns:
            The GradeResult or FailedGradeResult object.

        Raises:
            KeyError: If submission_id not found.
        """
        if submission_id not in self._grades:
            raise KeyError(f"Grade not found: {submission_id}")
        return self._grades[submission_id]

    # =========================================================================
    # Validation
    # =========================================================================

    def validate(self) -> list[str]:
        """Validate the EGF data.

        Returns:
            List of error messages (empty if valid).
        """
        errors: list[str] = []

        # Build indexes for consistency validation
        call_index = LLMCallIndex(call_ids=list(self._llm_calls.keys()))
        grade_index = GradeIndex(
            submission_ids=[
                g.submission_id
                for g in self._grades.values()
                if isinstance(g, GradeResult)
            ],
            failed_ids=[
                g.submission_id
                for g in self._grades.values()
                if isinstance(g, FailedGradeResult)
            ],
        )
        comp_index = ComparisonIndex(comparison_ids=list(self._comparisons.keys()))

        # Build manifest for validation
        stats = self.statistics
        manifest = Manifest(
            egf_version=self._egf_version,
            grading_id=self._grading_id,
            created_at=self._created_at or 0,
            source=self._source,
            grading_config=self._grading_config,
            statistics=stats,
            content_hash=self._content_hash or "",
        )

        # Consistency validation
        errors.extend(
            validate_consistency(
                manifest,
                call_index,
                grade_index,
                list(self._grades.values()),
                comp_index,
                list(self._comparisons.values()),
            )
        )

        # Distribution validation
        errors.extend(
            validate_all_distributions(
                self.successful_grades,
                self.max_grade,
            )
        )

        return errors

    # =========================================================================
    # File Operations
    # =========================================================================

    def save(self, path: str | Path) -> None:
        """Save to file.

        Computes content_hash and created_at timestamp.
        Validates before saving.

        If saving an ephemeral EGF (loaded from directory), a new UUID
        will be auto-generated, and a warning will be printed.

        Args:
            path: Output file path.

        Raises:
            ValueError: If no grades exist.
            EGFValidationError: If validation fails.
        """
        if not self._grades:
            raise ValueError("Cannot save EGF with no grades")

        # Auto-generate UUID for ephemeral EGFs
        if self.is_ephemeral:
            import sys

            new_id = str(uuid.uuid4())
            print(
                f"Warning: Saving ephemeral EGF. "
                f"Generated new grading_id: {new_id}",
                file=sys.stderr,
            )
            self._grading_id = new_id

        # Set timestamp
        self._created_at = int(time.time() * 1000)

        # Build data structures
        stats = self.statistics

        # Create ZIP in memory to compute hash first
        buffer = BytesIO()
        with ZipFile(buffer, "w") as zf:
            # Write LLM call index
            call_index = LLMCallIndex(call_ids=list(self._llm_calls.keys()))
            zf.writestr("llm_calls/_index.json", json.dumps(call_index.to_dict()))

            # Write LLM calls
            for call_id, call in self._llm_calls.items():
                zf.writestr(f"llm_calls/{call_id}.json", json.dumps(call.to_dict()))

            # Write grade index
            grade_index = GradeIndex(
                submission_ids=[
                    g.submission_id
                    for g in self._grades.values()
                    if isinstance(g, GradeResult)
                ],
                failed_ids=[
                    g.submission_id
                    for g in self._grades.values()
                    if isinstance(g, FailedGradeResult)
                ],
            )
            zf.writestr("grades/_index.json", json.dumps(grade_index.to_dict()))

            # Write grades
            for sub_id, grade in self._grades.items():
                zf.writestr(f"grades/{sub_id}.json", json.dumps(grade.to_dict()))

            # Write comparisons (if any)
            if self._comparisons:
                comp_index = ComparisonIndex(
                    comparison_ids=list(self._comparisons.keys())
                )
                zf.writestr(
                    "comparisons/_index.json", json.dumps(comp_index.to_dict())
                )
                for comp_id, comp in self._comparisons.items():
                    zf.writestr(
                        f"comparisons/{comp_id}.json", json.dumps(comp.to_dict())
                    )

        # Compute content hash
        buffer.seek(0)
        with ZipFile(buffer, "r") as zf:
            self._content_hash = compute_content_hash(zf)

        # Validate before final save
        errors = self.validate()
        if errors:
            raise EGFValidationError(errors)

        # Write final file with manifest
        path = Path(path)
        with ZipFile(path, "w") as zf:
            # Write manifest
            manifest = Manifest(
                egf_version=self._egf_version,
                grading_id=self._grading_id,
                created_at=self._created_at,
                source=self._source,
                grading_config=self._grading_config,
                statistics=stats,
                content_hash=self._content_hash,
            )
            zf.writestr("manifest.json", json.dumps(manifest.to_dict(), indent=2))

            # Write LLM call index
            call_index = LLMCallIndex(call_ids=list(self._llm_calls.keys()))
            zf.writestr("llm_calls/_index.json", json.dumps(call_index.to_dict()))

            # Write LLM calls
            for call_id, call in self._llm_calls.items():
                zf.writestr(f"llm_calls/{call_id}.json", json.dumps(call.to_dict()))

            # Write grade index
            zf.writestr("grades/_index.json", json.dumps(grade_index.to_dict()))

            # Write grades
            for sub_id, grade in self._grades.items():
                zf.writestr(f"grades/{sub_id}.json", json.dumps(grade.to_dict()))

            # Write comparisons (if any)
            if self._comparisons:
                comp_index = ComparisonIndex(
                    comparison_ids=list(self._comparisons.keys())
                )
                zf.writestr(
                    "comparisons/_index.json", json.dumps(comp_index.to_dict())
                )
                for comp_id, comp in self._comparisons.items():
                    zf.writestr(
                        f"comparisons/{comp_id}.json", json.dumps(comp.to_dict())
                    )

    def close(self) -> None:
        """Close underlying ZIP file if reading."""
        if self._zipfile is not None:
            self._zipfile.close()
            self._zipfile = None

    def __enter__(self) -> EGF:
        """Context manager entry."""
        return self

    def __exit__(self, *args: Any) -> None:
        """Context manager exit."""
        self.close()
