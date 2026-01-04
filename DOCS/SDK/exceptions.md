# EGF SDK Exceptions

This document covers the exception hierarchy for the EGF SDK. For the main SDK reference, see [SDK.md](../SDK.md).

---

## Exception Hierarchy

```
EGFError
├── EGFValidationError
├── EGFStructureError
└── EGFConsistencyError
```

All exceptions inherit from `EGFError`, which inherits from Python's `Exception`.

---

## EGFError

Base exception for all EGF errors.

```python
from egf import EGFError

try:
    egf = EGF.open("file.egf")
except EGFError as e:
    print(f"EGF error: {e}")
```

---

## EGFValidationError

Raised when validation fails. Contains a list of error messages.

```python
from egf import EGF, EGFValidationError

try:
    with EGF.open("bad.egf") as egf:
        pass
except EGFValidationError as e:
    print(f"Validation failed with {len(e.errors)} errors:")
    for error in e.errors:
        print(f"  - {error}")
```

**Attributes:**
- `errors` (list[str]): List of validation error messages

**Common causes:**
- Grade distributions don't sum to 1.0
- Grades outside valid range [0, max_grade]
- Missing required fields

---

## EGFStructureError

Raised when required files are missing or corrupted.

```python
from egf import EGF, EGFStructureError

try:
    with EGF.open("corrupt.egf") as egf:
        pass
except EGFStructureError as e:
    print(f"Structure error: {e}")
```

**Common causes:**
- manifest.json missing or invalid JSON
- llm_calls/_index.json missing
- grades/_index.json missing
- Referenced LLM call or grade files missing
- ZIP archive corruption

---

## EGFConsistencyError

Raised when data consistency checks fail.

```python
from egf import EGF, EGFConsistencyError

try:
    with EGF.open("inconsistent.egf") as egf:
        pass
except EGFConsistencyError as e:
    print(f"Consistency error: {e}")
```

**Common causes:**
- call_ids referenced in grades don't exist in llm_calls index
- submission_count doesn't match actual number of grade files
- graded_count doesn't match number of successful grades
- total_llm_calls doesn't match number of LLM call files
