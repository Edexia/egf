"""Tests for type aliases."""

from egf import (
    UUID,
    CallId,
    Grade,
    Probability,
    ProbabilityDistribution,
    SemVer,
    SHA256Hash,
    SubmissionId,
    UnixMillis,
)


def test_type_aliases_exist() -> None:
    """Test that all type aliases are exported."""
    # Just verify they can be accessed
    assert UUID is not None
    assert UnixMillis is not None
    assert SHA256Hash is not None
    assert SemVer is not None
    assert CallId is not None
    assert SubmissionId is not None
    assert Probability is not None
    assert Grade is not None
    assert ProbabilityDistribution is not None


def test_type_alias_assignments() -> None:
    """Test that type aliases work with expected values."""
    uuid_val: UUID = "550e8400-e29b-41d4-a716-446655440000"
    assert uuid_val == "550e8400-e29b-41d4-a716-446655440000"

    timestamp: UnixMillis = 1736942400000
    assert timestamp == 1736942400000

    hash_val: SHA256Hash = "sha256:" + "a" * 64
    assert hash_val.startswith("sha256:")

    version: SemVer = "1.0.0"
    assert version == "1.0.0"

    call_id: CallId = "call_001"
    assert call_id == "call_001"

    sub_id: SubmissionId = "student_a"
    assert sub_id == "student_a"

    prob: Probability = 0.5
    assert 0.0 <= prob <= 1.0

    grade: Grade = 15
    assert isinstance(grade, int)

    dist: ProbabilityDistribution = [0.0, 0.5, 0.5]
    assert sum(dist) == 1.0
