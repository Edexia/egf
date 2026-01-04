"""Type aliases for the EGF SDK.

These types correspond to the EGF specification Section 10.1.
"""

from __future__ import annotations

from typing import TypeAlias

# Primitive type aliases matching EGF Spec Section 10.1
UUID: TypeAlias = str
"""UUID v4 format: 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'"""

UnixMillis: TypeAlias = int
"""Integer milliseconds since 1970-01-01T00:00:00Z"""

SHA256Hash: TypeAlias = str
"""Format: 'sha256:' followed by 64 lowercase hex characters"""

SemVer: TypeAlias = str
"""Semantic version: 'MAJOR.MINOR.PATCH'"""

CallId: TypeAlias = str
"""Unique call identifier, alphanumeric and underscores"""

SubmissionId: TypeAlias = str
"""Unique submission identifier, alphanumeric and underscores"""

ComparisonId: TypeAlias = str
"""Unique comparison identifier, alphanumeric and underscores"""

Probability: TypeAlias = float
"""Float in range [0.0, 1.0]"""

Grade: TypeAlias = int
"""Integer in range [0, max_grade]"""

ProbabilityDistribution: TypeAlias = list[Probability]
"""Array of length (max_grade + 1) where values sum to 1.0"""
