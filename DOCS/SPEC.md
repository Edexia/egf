# Specification for the Edexia Grading File (.egf), v0

Note that justifications for technical decisions are marked with [<integer>].

## 1. Overview

An .egf file is a ZIP archive [1] containing the complete record of an LLM-based grading run against an Edexia Data Format (.edf) package. One .egf file represents one grading session for one task.

An .egf file captures:
- A registry of LLM calls that contributed to grading outcomes
- Per-submission grading results including best grade, grade distributions, optional justifications, and traceability to specific LLM calls

An .egf file, once created, should have immutable data. Re-grading the same task should produce a new .egf file with a new grading_id. Downstream systems can compare multiple .egf files for the same source task to analyze grading consistency.

## 2. Grades

All grades must be represented as integers, consistent with the EDF specification. Grade values must fall within the range [0, max_grade] as defined by the source EDF.

## 3. Folder Structure

```
grading.egf
├── manifest.json
├── llm_calls/
│   ├── _index.json
│   └── {call_id}.json
└── grades/
    ├── _index.json
    └── {submission_id}.json
```

The manifest.json file is required. The llm_calls/_index.json file is required (may list an empty array if no calls were made). The grades/_index.json file is required. Each LLM call must have a corresponding JSON file in the llm_calls/ directory. Each graded submission must have a corresponding JSON file in the grades/ directory.

## 4. File Specifications

### 4.1 manifest.json

The manifest declares the structure, contents, and provenance of the grading run.

```json
{
  "egf_version": "1.0.0",
  "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "created_at": 1736942400000,
  "source": {
    "task_id": "550e8400-e29b-41d4-a716-446655440000",
    "content_hash": "sha256:a1b2c3d4...",
    "created_at": 1736856000000,
    "max_grade": 20
  },
  "grading_config": {
    "description": "Consensus grading with Claude Sonnet. 3 independent passes per submission, majority vote for final grade. Temperature 0 for reproducibility."
  },
  "statistics": {
    "submission_count": 150,
    "graded_count": 150,
    "total_llm_calls": 450,
    "total_input_tokens": 1250000,
    "total_output_tokens": 375000
  },
  "content_hash": "sha256:..."
}
```

**Field Definitions:**

- **egf_version** (`SemVer` [6]): Semantic version of the EGF specification.
- **grading_id** (`UUID` [6]): UUID v4 uniquely identifying this grading run.
- **created_at** (`UnixMillis` [6]): Unix millisecond timestamp when grading completed.
- **source.task_id** (`UUID` [6]): The task_id from the source EDF file.
- **source.content_hash** (`SHA256Hash` [6]): The content_hash from the source EDF file. This enables verification that the correct EDF was used.
- **source.created_at** (`UnixMillis` [6]): The created_at timestamp from the source EDF file. Together with content_hash, this uniquely identifies the source.
- **source.max_grade** (`Grade` [6]): Copied from the source EDF for validation convenience.
- **grading_config.description** (`string`): Freeform description of the grading approach, models used, parameters, and any experimental notes. This field is intended for human readers and experiment tracking.
- **statistics.submission_count** (`number`): Number of submissions in the source EDF.
- **statistics.graded_count** (`number`): Number of submissions successfully graded. May be less than submission_count if errors occurred.
- **statistics.total_llm_calls** (`number`): Total number of LLM API calls made.
- **statistics.total_input_tokens** (`number`): Sum of input tokens across all calls.
- **statistics.total_output_tokens** (`number`): Sum of output tokens across all calls.
- **content_hash** (`SHA256Hash` [6]): SHA-256 hash of grading outputs (see Section 5).

### 4.2 llm_calls/_index.json

```json
{
  "call_ids": ["call_001", "call_002", "call_003"]
}
```

This file lists all LLM call IDs present in the llm_calls directory. The length of call_ids must equal total_llm_calls in the manifest.

### 4.3 llm_calls/{call_id}.json

This file contains a single LLM call that contributed to grading outcomes [2]. Only successful calls that produced usable results are recorded; transient failures (e.g., 429 rate limits) that were retried successfully are not logged.

```json
{
  "call_id": "call_001",
  "timestamp": 1736942400000,
  "model": "claude-sonnet-4-20250514",
  "parameters": {
    "temperature": 0.0,
    "max_tokens": 4096,
    "top_p": 1.0
  },
  "input": {
    "system": "You are an expert grader...",
    "messages": [
      {
        "role": "user",
        "content": "Grade the following submission..."
      }
    ]
  },
  "output": {
    "content": "Based on the rubric, this submission...",
    "stop_reason": "end_turn"
  },
  "usage": {
    "input_tokens": 2500,
    "output_tokens": 750,
    "latency_ms": 3200
  }
}
```

**Field Definitions:**

- **call_id** (`CallId` [6]): Unique identifier for this call. Must match the filename and be unique across all calls.
- **timestamp** (`UnixMillis` [6]): Unix millisecond timestamp when the call was initiated.
- **model** (`string`): Full model identifier string.
- **parameters** (`LLMParameters` [6]): LLM parameters used for this call.
  - **temperature** (`number`): Sampling temperature.
  - **max_tokens** (`number`): Maximum tokens in response.
  - **top_p** (`number`, optional): Nucleus sampling parameter.
  - Additional parameters may be included as needed.
- **input.system** (`string`, optional): System prompt (if applicable).
- **input.messages** (`Message[]` [6]): Array of message objects with role and content.
- **output.content** (`string`): The complete response text.
- **output.stop_reason** (`string`): Why generation stopped (e.g., "end_turn", "max_tokens", "stop_sequence").
- **usage.input_tokens** (`number`): Tokens in the input.
- **usage.output_tokens** (`number`): Tokens in the output.
- **usage.latency_ms** (`number`): Round-trip time in milliseconds.

### 4.4 grades/_index.json

```json
{
  "submission_ids": ["student_a_2024", "student_b_2024", "student_c_2024"],
  "failed_ids": ["student_d_2024"]
}
```

- **submission_ids**: List of successfully graded submission IDs.
- **failed_ids**: List of submission IDs that could not be graded due to errors.

The combined length of submission_ids and failed_ids must equal graded_count + (submission_count - graded_count) from the manifest.

### 4.5 grades/{submission_id}.json

```json
{
  "submission_id": "student_a_2024",
  "grade": 15,
  "confidence": 0.85,
  "grade_distribution": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.05, 0.15, 0.5, 0.2, 0.1, 0, 0, 0],
  "justification": "The submission demonstrates strong understanding of...",
  "call_ids": ["call_042", "call_043", "call_044"],
  "graded_at": 1736942450000,
  "metadata": {}
}
```

**Field Definitions:**

- **submission_id** (`SubmissionId` [6]): Must match the filename and the submission_id in the source EDF.
- **grade** (`Grade` [6]): The best/final grade as an integer in [0, max_grade].
- **confidence** (`Probability` [6], optional): Confidence score in [0, 1] representing the grader's certainty.
- **grade_distribution** (`ProbabilityDistribution` [6]): Array of length max_grade + 1 representing the probability distribution over possible grades. Index i contains the probability of grade i. All values must be non-negative and sum to 1.0 (within floating-point tolerance).
- **justification** (`string | null`, optional): Human-readable explanation for the grade.
- **call_ids** (`CallId[]` [6]): Array of call_id values from llm_calls/ that contributed to this grade. Enables full traceability.
- **graded_at** (`UnixMillis` [6]): Unix millisecond timestamp when grading completed for this submission.
- **metadata** (`Record<string, unknown>`): Object for strategy-specific metadata (e.g., intermediate grades from ensemble methods). **WARNING: Metadata MUST NOT contain ground truth grades or any data derived from ground truth. EGF files contain only LLM-predicted outputs. Ground truth belongs exclusively in the source EDF file. Including ground truth in EGF metadata could lead to data leakage and invalidate evaluation results.**

**Grade Distribution Semantics:**

The grade_distribution represents the LLM grader's uncertainty about the correct grade. Unlike the EDF's three-tier distribution (optimistic/expected/pessimistic) which models human marker noise, this single distribution represents the LLM's epistemic uncertainty given the submission and rubric.

A high-confidence grade will have a sharp distribution (most probability mass on one or two adjacent grades). A low-confidence grade will have a flatter distribution spread across multiple grades.

### 4.6 Failed Submission Records

For submissions that could not be graded, a partial record should still be created:

```json
{
  "submission_id": "student_d_2024",
  "grade": null,
  "confidence": null,
  "grade_distribution": null,
  "justification": null,
  "call_ids": ["call_100", "call_101"],
  "graded_at": null,
  "error": {
    "code": "content_policy_violation",
    "message": "Submission content triggered safety filters",
    "fatal": true
  },
  "metadata": {}
}
```

## 5. Content Hash Algorithm

The content_hash in the manifest covers grading outputs to detect tampering or corruption.

### 5.1 Algorithm

1. Collect all grade files: grades/{submission_id}.json for each submission_id in _index.json (including failed_ids).

2. Sort the file paths alphabetically.

3. For each file in sorted order, append to a byte buffer:
   - The file path encoded as UTF-8
   - A null byte (0x00)
   - The raw file contents
   - A null byte (0x00)

4. Compute the SHA-256 hash of the concatenated buffer.

5. Format as "sha256:" followed by the 64-character lowercase hexadecimal digest.

Note: llm_calls.json is excluded from the content hash because it contains operational details (latency, timestamps) that may vary without affecting grading outcomes [3].

## 6. Validation

### 6.1 Structural Validation

- manifest.json must exist and be valid JSON.
- llm_calls/_index.json must exist and be valid JSON.
- grades/_index.json must exist and be valid JSON.
- For each ID in llm_calls/_index.json, llm_calls/{id}.json must exist.
- For each ID in grades/_index.json (submission_ids and failed_ids), grades/{id}.json must exist.

### 6.2 Consistency Validation

- All call_ids referenced in grade files must exist in llm_calls/_index.json.
- len(call_ids) in llm_calls/_index.json must equal total_llm_calls in the manifest.
- The sum of len(submission_ids) + len(failed_ids) must equal submission_count in the manifest.
- len(submission_ids) must equal graded_count in the manifest.
- Each grade must be in [0, max_grade] or null (for failed submissions).

### 6.3 Grade Distribution Validation

- Each grade_distribution must be an array of length max_grade + 1.
- All values must be non-negative.
- Values must sum to 1.0 (tolerance: 0.0001).

### 6.4 Source Validation

When an EGF is used alongside its source EDF:
- source.task_id must match the EDF's task_id.
- source.content_hash must match the EDF's content_hash.
- source.created_at must match the EDF's created_at.
- source.max_grade must match the EDF's max_grade.
- All submission_ids in the EGF must exist in the EDF.

## 7. Relationship to EDF

```
┌─────────────────────────────────────────────────────────────┐
│                        task.edf                             │
│  ┌─────────────┐  ┌─────────────────────────────────────┐  │
│  │   Rubric    │  │          Submissions                │  │
│  │   Prompt    │  │  ┌─────────┐ ┌─────────┐           │  │
│  │   Metadata  │  │  │Content  │ │Content  │  ...      │  │
│  │             │  │  │GT Grade │ │GT Grade │           │  │
│  │             │  │  │GT Dist  │ │GT Dist  │           │  │
│  └─────────────┘  │  └─────────┘ └─────────┘           │  │
│                   └─────────────────────────────────────────┤
└─────────────────────────────────────────────────────────────┘
                              │
                              │ Grading Run
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       grading.egf                           │
│  ┌─────────────┐  ┌─────────────────────────────────────┐  │
│  │ llm_calls/  │  │          grades/                    │  │
│  │             │  │  ┌─────────┐ ┌─────────┐           │  │
│  │ call_001    │  │  │LLM Grade│ │LLM Grade│  ...      │  │
│  │ call_002    │  │  │LLM Dist │ │LLM Dist │           │  │
│  │ ...         │  │  │Justify  │ │Justify  │           │  │
│  │             │  │  │Call IDs │ │Call IDs │           │  │
│  └─────────────┘  │  └─────────┘ └─────────┘           │  │
│                   └─────────────────────────────────────────┤
└─────────────────────────────────────────────────────────────┘
```

The EDF contains ground truth grades and human-marker noise distributions. The EGF contains LLM-predicted grades and LLM uncertainty distributions. Comparing these enables evaluation of LLM grading accuracy.

## 8. Defense

Each footnote is represented as a strongly typed decision record.

### [1] Archive Format

```json
{
  "decision_id": 1,
  "question": "What archive format should be used for .egf files?",
  "chosen": "zip",
  "alternatives": [
    {
      "option": "zip",
      "pros": [
        "Easy inspection with standard tools (unzip, grep)",
        "Supports range requests for partial extraction",
        "Natural handling of binary data",
        "Consistent with .edf format"
      ],
      "cons": [
        "No built-in compression dictionary sharing",
        "Slightly higher overhead than single-file formats"
      ]
    },
    {
      "option": "sqlite",
      "pros": [
        "ACID transactions",
        "Efficient queries on structured data"
      ],
      "cons": [
        "Requires specialized tooling to inspect",
        "Overkill for append-only grading logs"
      ]
    },
    {
      "option": "single_json_file",
      "pros": [
        "Simplest possible format",
        "Single file to manage"
      ],
      "cons": [
        "Must parse entire file to access any part",
        "No support for binary data",
        "Poor performance for large grading runs"
      ]
    },
    {
      "option": "protobuf",
      "pros": [
        "Compact binary format",
        "Strong typing via schema"
      ],
      "cons": [
        "Requires specialized tooling to inspect",
        "Schema evolution complexity"
      ]
    }
  ],
  "rationale": "ZIP provides the best balance of inspectability, tooling support, and consistency with the EDF format."
}
```

### [2] LLM Call Storage Structure

```json
{
  "decision_id": 2,
  "question": "How should LLM calls be stored within the archive?",
  "chosen": "individual_files",
  "alternatives": [
    {
      "option": "individual_files",
      "pros": [
        "Efficient streaming writes during grading",
        "Each call written independently without re-serialization",
        "Parallel write-friendly"
      ],
      "cons": [
        "More files to manage",
        "Slightly higher filesystem overhead"
      ]
    },
    {
      "option": "single_json_array",
      "pros": [
        "Single file to grep",
        "Simpler directory structure"
      ],
      "cons": [
        "Requires parsing and re-serializing entire file for each append",
        "Poor write performance at scale",
        "Memory pressure for large grading runs"
      ]
    },
    {
      "option": "jsonl",
      "pros": [
        "Append-friendly",
        "Line-by-line streaming"
      ],
      "cons": [
        "Less common in JSON tooling",
        "Inconsistent with other files in archive"
      ]
    }
  ],
  "rationale": "Individual files enable efficient streaming writes. Appending to a single JSON array requires parsing and re-serializing all previous calls, which is prohibitive for large grading runs."
}
```

### [3] Content Hash Scope

```json
{
  "decision_id": 3,
  "question": "What should be included in the content hash?",
  "chosen": "grades_only",
  "alternatives": [
    {
      "option": "grades_only",
      "pros": [
        "Hash changes only when grading outcomes change",
        "Operational variations (latency, timestamps) do not affect hash",
        "Enables comparison of grading results across runs"
      ],
      "cons": [
        "Does not detect tampering of LLM call logs"
      ]
    },
    {
      "option": "grades_and_llm_calls",
      "pros": [
        "Complete integrity verification",
        "Detects any modification to the archive"
      ],
      "cons": [
        "Hash changes for operationally identical runs with different latencies",
        "Reduces usefulness for result comparison"
      ]
    },
    {
      "option": "all_files",
      "pros": [
        "Maximum integrity coverage"
      ],
      "cons": [
        "Manifest changes would invalidate hash",
        "Circular dependency issues"
      ]
    }
  ],
  "rationale": "The content hash answers 'did the grading outputs change?' not 'was the grading process identical?'. Two runs with identical grades but different latencies should produce the same content hash."
}
```

### [4] Transient Error Logging

```json
{
  "decision_id": 4,
  "question": "Should transient errors (e.g., 429 rate limits) be logged?",
  "chosen": "exclude",
  "alternatives": [
    {
      "option": "exclude",
      "pros": [
        "Avoids inundation of retry noise",
        "Smaller archive size",
        "Focus on calls that contributed to outcomes"
      ],
      "cons": [
        "Loss of operational debugging information",
        "Cannot reconstruct exact API interaction sequence"
      ]
    },
    {
      "option": "include_all",
      "pros": [
        "Complete audit trail",
        "Useful for debugging API issues"
      ],
      "cons": [
        "Massive file bloat during rate limiting",
        "Noise obscures meaningful data",
        "429 storms could produce millions of entries"
      ]
    },
    {
      "option": "include_with_flag",
      "pros": [
        "Preserves information with filtering option"
      ],
      "cons": [
        "Still subject to bloat",
        "Complexity in downstream processing"
      ]
    }
  ],
  "rationale": "Transient failures that were successfully retried add no analytical value and would inundate the archive during rate limiting events. Only successful calls that contributed to grading outcomes are recorded."
}
```

### [5] Grading Configuration Structure

```json
{
  "decision_id": 5,
  "question": "How should grading configuration be represented?",
  "chosen": "freeform_description",
  "alternatives": [
    {
      "option": "freeform_description",
      "pros": [
        "Flexible for diverse experimental setups",
        "Human-readable experiment notes",
        "No schema maintenance burden"
      ],
      "cons": [
        "Not machine-parseable",
        "No validation possible"
      ]
    },
    {
      "option": "structured_strategy",
      "pros": [
        "Machine-readable",
        "Enables automated comparison of configurations"
      ],
      "cons": [
        "Cannot anticipate all grading strategies",
        "Schema evolution challenges",
        "Forces artificial categorization"
      ]
    },
    {
      "option": "hybrid",
      "pros": [
        "Best of both approaches"
      ],
      "cons": [
        "Complexity",
        "Unclear which fields are authoritative"
      ]
    }
  ],
  "rationale": "Grading strategies are experimental and rapidly evolving. A freeform description field allows detailed documentation of any approach without constraining innovation or requiring schema updates."
}
```

### [6] Type System

```json
{
  "decision_id": 6,
  "question": "How should types be documented and enforced?",
  "chosen": "typescript_definitions_with_invariants",
  "alternatives": [
    {
      "option": "typescript_definitions_with_invariants",
      "pros": [
        "Familiar syntax for most developers",
        "Precise specification of all fields",
        "Explicit invariants catch logical errors",
        "Can be used to generate validation code"
      ],
      "cons": [
        "Requires separate validation implementation",
        "TypeScript-specific syntax may be unfamiliar to some"
      ]
    },
    {
      "option": "json_schema",
      "pros": [
        "Standard format with tooling support",
        "Can be used directly for validation"
      ],
      "cons": [
        "Verbose and harder to read",
        "Cannot express cross-field invariants",
        "Limited type expressiveness"
      ]
    },
    {
      "option": "prose_only",
      "pros": [
        "No additional specification overhead",
        "Flexible interpretation"
      ],
      "cons": [
        "Ambiguous edge cases",
        "Implementation inconsistencies",
        "No automated validation possible"
      ]
    }
  ],
  "rationale": "TypeScript-style definitions provide clear, readable type specifications that most developers can understand. Explicit invariants in Section 10.5 capture cross-field validation rules that JSON Schema cannot express. JSON does not distinguish integers from floats, so implementations must validate that integer-typed fields contain whole numbers."
}
```

## 9. Extensibility

### 9.1 Version Handling

The egf_version field uses semantic versioning (MAJOR.MINOR.PATCH):

- **MAJOR**: Breaking changes. Readers should reject files with a higher major version than they support.
- **MINOR**: Backward-compatible additions. New optional fields may be added. Readers should ignore unrecognized fields.
- **PATCH**: Clarifications and bug fixes to the specification. No structural changes.

Implementations should parse the version string and validate compatibility before processing.

### 9.2 Reserved Fields

The following top-level keys in manifest.json are reserved for future use:

- `extensions`: Object for official specification extensions
- `experimental`: Object for experimental features under development

Implementations must not use these keys for custom purposes.

### 9.3 Custom Metadata

The `metadata` field in grade files (grades/{submission_id}.json) is designated for implementation-specific data. Implementations may store arbitrary JSON values here without coordination.

**⚠️ CRITICAL: Ground Truth Prohibition**

The metadata field MUST NOT contain:
- Ground truth grades from the source EDF
- Human-assigned grades or scores
- Any data derived from or correlated with ground truth
- Pre-computed accuracy metrics that embed ground truth

EGF files are designed to store **LLM-predicted outputs only**. Ground truth data belongs exclusively in the source EDF. Mixing ground truth into EGF metadata compromises the integrity of evaluation pipelines and can lead to:
- Data leakage during model training or prompt optimization
- Inflated accuracy metrics from inadvertent ground truth exposure
- Invalidated research results

For manifest-level custom data, implementations should use the `x-` prefix convention:

```json
{
  "egf_version": "1.0.0",
  "grading_id": "...",
  "x-myorg-experiment-id": "exp_2024_001",
  "x-myorg-gpu-hours": 12.5
}
```

### 9.4 LLM Call Extensions

The `parameters` and `usage` objects in LLM call files are open for extension. Implementations may include additional provider-specific fields:

```json
{
  "parameters": {
    "temperature": 0.0,
    "max_tokens": 4096,
    "x-anthropic-thinking-budget": 10000
  },
  "usage": {
    "input_tokens": 2500,
    "output_tokens": 750,
    "latency_ms": 3200,
    "x-anthropic-thinking-tokens": 5000
  }
}
```

### 9.5 Future Considerations

The following features are explicitly out of scope for v1 but may be added in future versions:

- **Partial grading runs**: Resumable grading sessions
- **Multi-task grading**: Single EGF covering multiple EDF sources
- **Streaming results**: Real-time grade updates during grading
- **Binary attachments**: Embedded images or artifacts from LLM responses

## 10. Types

This section provides formal type definitions for all JSON structures. Implementations should validate against these types.

### 10.1 Primitive Types

```typescript
type UUID = string;          // UUID v4 format: "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx"
type UnixMillis = number;    // Integer milliseconds since 1970-01-01T00:00:00Z
type SHA256Hash = string;    // Format: "sha256:" followed by 64 lowercase hex characters
type SemVer = string;        // Semantic version: "MAJOR.MINOR.PATCH"
type CallId = string;        // Unique call identifier, alphanumeric and underscores
type SubmissionId = string;  // Unique submission identifier, alphanumeric and underscores
type Probability = number;   // Float in range [0.0, 1.0]
type Grade = number;         // Integer in range [0, max_grade]
```

### 10.2 Manifest Types

```typescript
interface Manifest {
  egf_version: SemVer;
  grading_id: UUID;
  created_at: UnixMillis;
  source: Source;
  grading_config: GradingConfig;
  statistics: Statistics;
  content_hash: SHA256Hash;
}

interface Source {
  task_id: UUID;
  content_hash: SHA256Hash;
  created_at: UnixMillis;
  max_grade: Grade;
}

interface GradingConfig {
  description: string;
}

interface Statistics {
  submission_count: number;  // Non-negative integer
  graded_count: number;      // Non-negative integer, <= submission_count
  total_llm_calls: number;   // Non-negative integer
  total_input_tokens: number;   // Non-negative integer
  total_output_tokens: number;  // Non-negative integer
}
```

### 10.3 LLM Call Types

```typescript
interface LLMCallIndex {
  call_ids: CallId[];
}

interface LLMCall {
  call_id: CallId;
  timestamp: UnixMillis;
  model: string;
  parameters: LLMParameters;
  input: LLMInput;
  output: LLMOutput;
  usage: LLMUsage;
}

interface LLMParameters {
  temperature: number;        // Float, typically [0.0, 2.0]
  max_tokens: number;         // Positive integer
  top_p?: number;             // Optional, float in [0.0, 1.0]
  [key: string]: unknown;     // Additional provider-specific parameters
}

interface LLMInput {
  system?: string;            // Optional system prompt
  messages: Message[];
}

interface Message {
  role: "user" | "assistant";
  content: string;
}

interface LLMOutput {
  content: string;
  stop_reason: "end_turn" | "max_tokens" | "stop_sequence" | string;
}

interface LLMUsage {
  input_tokens: number;       // Non-negative integer
  output_tokens: number;      // Non-negative integer
  latency_ms: number;         // Non-negative integer
  [key: string]: unknown;     // Additional provider-specific metrics
}
```

### 10.4 Grade Types

```typescript
interface GradeIndex {
  submission_ids: SubmissionId[];
  failed_ids: SubmissionId[];
}

interface GradeResult {
  submission_id: SubmissionId;
  grade: Grade;
  confidence?: Probability;                    // Optional
  grade_distribution: ProbabilityDistribution;
  justification?: string;                      // Optional, may be null
  call_ids: CallId[];
  graded_at: UnixMillis;
  metadata: Record<string, unknown>;
}

interface FailedGradeResult {
  submission_id: SubmissionId;
  grade: null;
  confidence: null;
  grade_distribution: null;
  justification: null;
  call_ids: CallId[];                          // Calls attempted before failure
  graded_at: null;
  error: GradeError;
  metadata: Record<string, unknown>;
}

interface GradeError {
  code: string;              // Machine-readable error code
  message: string;           // Human-readable description
  fatal: boolean;            // Whether the error is recoverable
}

// Array of length (max_grade + 1) where values sum to 1.0
type ProbabilityDistribution = Probability[];
```

### 10.5 Type Invariants

The following invariants must hold for a valid EGF file:

1. `statistics.submission_count == len(grade_index.submission_ids) + len(grade_index.failed_ids)`
2. `statistics.graded_count == len(grade_index.submission_ids)`
3. `statistics.total_llm_calls == len(llm_call_index.call_ids)`
4. `for each grade_result: len(grade_result.grade_distribution) == source.max_grade + 1`
5. `for each grade_result: sum(grade_result.grade_distribution) ≈ 1.0` (tolerance: 0.0001)
6. `for each grade_result: 0 <= grade_result.grade <= source.max_grade`
7. `for each grade_result: all call_ids exist in llm_call_index.call_ids`

## 11. Example: Complete Minimal EGF

```
minimal.egf
├── manifest.json
├── llm_calls/
│   ├── _index.json
│   └── call_001.json
└── grades/
    ├── _index.json
    └── student_a.json
```

**manifest.json:**
```json
{
  "egf_version": "1.0.0",
  "grading_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "created_at": 1736942400000,
  "source": {
    "task_id": "550e8400-e29b-41d4-a716-446655440000",
    "content_hash": "sha256:a1b2c3d4e5f6...",
    "created_at": 1736856000000,
    "max_grade": 5
  },
  "grading_config": {
    "description": "Single-pass grading with Claude Sonnet. Temperature 0 for reproducibility."
  },
  "statistics": {
    "submission_count": 1,
    "graded_count": 1,
    "total_llm_calls": 1,
    "total_input_tokens": 2500,
    "total_output_tokens": 300
  },
  "content_hash": "sha256:9f8e7d6c5b4a..."
}
```

**llm_calls/_index.json:**
```json
{
  "call_ids": ["call_001"]
}
```

**llm_calls/call_001.json:**
```json
{
  "call_id": "call_001",
  "timestamp": 1736942400000,
  "model": "claude-sonnet-4-20250514",
  "parameters": {
    "temperature": 0.0,
    "max_tokens": 1024
  },
  "input": {
    "system": "You are an expert grader. Grade on a scale of 0-5.",
    "messages": [
      {"role": "user", "content": "Rubric: ...\n\nSubmission: ..."}
    ]
  },
  "output": {
    "content": "Grade: 4\n\nJustification: The response shows...",
    "stop_reason": "end_turn"
  },
  "usage": {
    "input_tokens": 2500,
    "output_tokens": 300,
    "latency_ms": 2100
  }
}
```

**grades/_index.json:**
```json
{
  "submission_ids": ["student_a"],
  "failed_ids": []
}
```

**grades/student_a.json:**
```json
{
  "submission_id": "student_a",
  "grade": 4,
  "confidence": 0.9,
  "grade_distribution": [0.0, 0.0, 0.0, 0.05, 0.85, 0.1],
  "justification": "The response shows strong understanding of the core concepts with minor gaps in application.",
  "call_ids": ["call_001"],
  "graded_at": 1736942402100,
  "metadata": {}
}
```