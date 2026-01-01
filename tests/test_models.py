"""Tests for data models."""

from typing import Any

from egf.models import (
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


class TestSource:
    """Tests for Source model."""

    def test_to_dict(self) -> None:
        source = Source(
            task_id="task-123",
            content_hash="sha256:abc",
            created_at=1736856000000,
            max_grade=20,
        )
        d = source.to_dict()
        assert d["task_id"] == "task-123"
        assert d["content_hash"] == "sha256:abc"
        assert d["created_at"] == 1736856000000
        assert d["max_grade"] == 20

    def test_from_dict(self) -> None:
        d = {
            "task_id": "task-123",
            "content_hash": "sha256:abc",
            "created_at": 1736856000000,
            "max_grade": 20,
        }
        source = Source.from_dict(d)
        assert source.task_id == "task-123"
        assert source.max_grade == 20


class TestGradingConfig:
    """Tests for GradingConfig model."""

    def test_to_dict(self) -> None:
        config = GradingConfig(description="Test config")
        assert config.to_dict() == {"description": "Test config"}

    def test_from_dict(self) -> None:
        config = GradingConfig.from_dict({"description": "Test"})
        assert config.description == "Test"


class TestStatistics:
    """Tests for Statistics model."""

    def test_to_dict(self) -> None:
        stats = Statistics(
            submission_count=100,
            graded_count=95,
            total_llm_calls=300,
            total_input_tokens=500000,
            total_output_tokens=150000,
        )
        d = stats.to_dict()
        assert d["submission_count"] == 100
        assert d["graded_count"] == 95
        assert d["total_llm_calls"] == 300
        assert d["total_input_tokens"] == 500000
        assert d["total_output_tokens"] == 150000

    def test_from_dict(self) -> None:
        d = {
            "submission_count": 100,
            "graded_count": 95,
            "total_llm_calls": 300,
            "total_input_tokens": 500000,
            "total_output_tokens": 150000,
        }
        stats = Statistics.from_dict(d)
        assert stats.submission_count == 100


class TestManifest:
    """Tests for Manifest model."""

    def test_roundtrip(self) -> None:
        manifest = Manifest(
            egf_version="1.0.0",
            grading_id="abc-123",
            created_at=1736942400000,
            source=Source(
                task_id="task-1",
                content_hash="sha256:hash",
                created_at=1736856000000,
                max_grade=20,
            ),
            grading_config=GradingConfig(description="Test"),
            statistics=Statistics(
                submission_count=1,
                graded_count=1,
                total_llm_calls=1,
                total_input_tokens=100,
                total_output_tokens=50,
            ),
            content_hash="sha256:content",
        )
        d = manifest.to_dict()
        restored = Manifest.from_dict(d)
        assert restored.egf_version == manifest.egf_version
        assert restored.grading_id == manifest.grading_id
        assert restored.source.task_id == manifest.source.task_id


class TestLLMCallIndex:
    """Tests for LLMCallIndex model."""

    def test_roundtrip(self) -> None:
        index = LLMCallIndex(call_ids=["call_001", "call_002"])
        d = index.to_dict()
        restored = LLMCallIndex.from_dict(d)
        assert restored.call_ids == ["call_001", "call_002"]


class TestLLMParameters:
    """Tests for LLMParameters model."""

    def test_with_optional_fields(self) -> None:
        params = LLMParameters(
            temperature=0.5,
            max_tokens=1000,
            top_p=0.9,
            extra={"custom_param": "value"},
        )
        d = params.to_dict()
        assert d["temperature"] == 0.5
        assert d["top_p"] == 0.9
        assert d["custom_param"] == "value"

    def test_without_optional_fields(self) -> None:
        params = LLMParameters(temperature=0.0, max_tokens=100)
        d = params.to_dict()
        assert "top_p" not in d

    def test_from_dict_with_extra(self) -> None:
        d = {
            "temperature": 0.5,
            "max_tokens": 100,
            "top_p": 0.9,
            "custom": "value",
        }
        params = LLMParameters.from_dict(d)
        assert params.extra["custom"] == "value"


class TestMessage:
    """Tests for Message model."""

    def test_roundtrip(self) -> None:
        msg = Message(role="user", content="Hello")
        d = msg.to_dict()
        restored = Message.from_dict(d)
        assert restored.role == "user"
        assert restored.content == "Hello"


class TestLLMInput:
    """Tests for LLMInput model."""

    def test_with_system(self) -> None:
        inp = LLMInput(
            messages=[Message(role="user", content="Hi")],
            system="You are a grader",
        )
        d = inp.to_dict()
        assert d["system"] == "You are a grader"
        assert len(d["messages"]) == 1

    def test_without_system(self) -> None:
        inp = LLMInput(messages=[Message(role="user", content="Hi")])
        d = inp.to_dict()
        assert "system" not in d

    def test_from_dict(self) -> None:
        d = {
            "messages": [{"role": "user", "content": "Hi"}],
            "system": "System",
        }
        inp = LLMInput.from_dict(d)
        assert inp.system == "System"
        assert len(inp.messages) == 1


class TestLLMOutput:
    """Tests for LLMOutput model."""

    def test_roundtrip(self) -> None:
        out = LLMOutput(content="Response", stop_reason="end_turn")
        d = out.to_dict()
        restored = LLMOutput.from_dict(d)
        assert restored.content == "Response"
        assert restored.stop_reason == "end_turn"


class TestLLMUsage:
    """Tests for LLMUsage model."""

    def test_with_extra(self) -> None:
        usage = LLMUsage(
            input_tokens=100,
            output_tokens=50,
            latency_ms=500,
            extra={"cache_hits": 5},
        )
        d = usage.to_dict()
        assert d["cache_hits"] == 5

    def test_from_dict_with_extra(self) -> None:
        d = {
            "input_tokens": 100,
            "output_tokens": 50,
            "latency_ms": 500,
            "thinking_tokens": 200,
        }
        usage = LLMUsage.from_dict(d)
        assert usage.extra["thinking_tokens"] == 200


class TestLLMCall:
    """Tests for LLMCall model."""

    def test_roundtrip(self) -> None:
        call = LLMCall(
            call_id="call_001",
            timestamp=1736942400000,
            model="claude-sonnet",
            parameters=LLMParameters(temperature=0.0, max_tokens=100),
            input=LLMInput(messages=[Message(role="user", content="Grade")]),
            output=LLMOutput(content="Grade: 15", stop_reason="end_turn"),
            usage=LLMUsage(input_tokens=100, output_tokens=50, latency_ms=500),
        )
        d = call.to_dict()
        restored = LLMCall.from_dict(d)
        assert restored.call_id == "call_001"
        assert restored.model == "claude-sonnet"


class TestGradeIndex:
    """Tests for GradeIndex model."""

    def test_roundtrip(self) -> None:
        index = GradeIndex(
            submission_ids=["sub_001", "sub_002"],
            failed_ids=["sub_003"],
        )
        d = index.to_dict()
        restored = GradeIndex.from_dict(d)
        assert len(restored.submission_ids) == 2
        assert len(restored.failed_ids) == 1


class TestGradeError:
    """Tests for GradeError model."""

    def test_roundtrip(self) -> None:
        error = GradeError(
            code="content_policy",
            message="Content violation",
            fatal=True,
        )
        d = error.to_dict()
        restored = GradeError.from_dict(d)
        assert restored.code == "content_policy"
        assert restored.fatal is True


class TestGradeResult:
    """Tests for GradeResult model."""

    def test_with_all_fields(self) -> None:
        result = GradeResult(
            submission_id="sub_001",
            grade=15,
            grade_distribution=[0.0] * 20 + [1.0],
            call_ids=["call_001"],
            graded_at=1736942400000,
            confidence=0.9,
            justification="Good work",
            metadata={"extra": "data"},
        )
        d = result.to_dict()
        assert d["confidence"] == 0.9
        assert d["justification"] == "Good work"

    def test_without_optional_fields(self) -> None:
        result = GradeResult(
            submission_id="sub_001",
            grade=15,
            grade_distribution=[0.0] * 20 + [1.0],
            call_ids=["call_001"],
            graded_at=1736942400000,
        )
        d = result.to_dict()
        assert "confidence" not in d
        assert "justification" not in d

    def test_from_dict(self) -> None:
        d = {
            "submission_id": "sub_001",
            "grade": 15,
            "grade_distribution": [0.0] * 20 + [1.0],
            "call_ids": ["call_001"],
            "graded_at": 1736942400000,
            "confidence": 0.85,
        }
        result = GradeResult.from_dict(d)
        assert result.confidence == 0.85
        assert result.metadata == {}


class TestFailedGradeResult:
    """Tests for FailedGradeResult model."""

    def test_to_dict(self) -> None:
        result = FailedGradeResult(
            submission_id="sub_002",
            call_ids=["call_002"],
            error=GradeError(code="error", message="Failed", fatal=True),
        )
        d = result.to_dict()
        assert d["grade"] is None
        assert d["confidence"] is None
        assert d["grade_distribution"] is None
        assert d["graded_at"] is None
        assert d["error"]["code"] == "error"

    def test_from_dict(self) -> None:
        d = {
            "submission_id": "sub_002",
            "call_ids": ["call_002"],
            "error": {"code": "error", "message": "Failed", "fatal": True},
            "grade": None,
        }
        result = FailedGradeResult.from_dict(d)
        assert result.submission_id == "sub_002"
        assert result.error.code == "error"

    def test_is_failed(self) -> None:
        failed_data: dict[str, Any] = {
            "grade": None,
            "error": {"code": "error", "message": "msg", "fatal": True},
        }
        assert FailedGradeResult.is_failed(failed_data) is True

        success_data: dict[str, Any] = {"grade": 15}
        assert FailedGradeResult.is_failed(success_data) is False
