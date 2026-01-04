# EGF SDK Validation

This document covers validation functions in the EGF SDK. For the main SDK reference, see [SDK.md](../SDK.md).

---

## validate_against_edf()

Cross-validate an EGF against its source EDF file or directory.

```python
from egf.validation import validate_against_edf

errors = validate_against_edf(egf, "source.edf")
if errors:
    print("EDF validation failed:")
    for error in errors:
        print(f"  - {error}")
else:
    print("Validation passed!")
```

**Parameters:**
- `egf` - An EGF instance
- `edf_path` - Path to the source .edf file or unzipped EDF directory

**Returns:** List of error messages (empty if valid)

**Checks performed:**
- task_id matches
- content_hash matches
- created_at matches
- max_grade matches
- All submission_ids in the EGF exist in the EDF

---

## EGF.validate()

Validate the EGF data internally.

```python
egf = EGF.reference_edf("task.edf", "Grading run")
# ... add grades ...

errors = egf.validate()
if errors:
    print("Validation errors:")
    for error in errors:
        print(f"  - {error}")
```

**Returns:** List of error messages (empty if valid)

**Checks performed:**
- Grade distributions have correct length (max_grade + 1)
- Grade distribution values are non-negative
- Grade distributions sum to 1.0 (within tolerance)
- Grades are within valid range [0, max_grade]
- All call_ids referenced in grades exist

---

## Validation on Open

When opening an EGF file, validation runs by default:

```python
# Validates automatically (default)
with EGF.open("grading.egf") as egf:
    pass

# Skip validation for speed
with EGF.open("grading.egf", validate=False) as egf:
    pass
```

Disabling validation is useful when:
- You trust the file source
- You need faster load times
- You're doing bulk processing and will validate later
