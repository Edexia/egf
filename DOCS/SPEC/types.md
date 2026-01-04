# EGF Type Definitions

This document defines all types used in EGF files. For an overview of the format, see [SPEC.md](../SPEC.md).

---

## Primitive Types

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

JSON does not distinguish integers from floats. Implementations must validate that integer-typed fields (Grade, UnixMillis, token counts) contain whole numbers.

---

## Manifest Types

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

---

## LLM Call Types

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

---

## Grade Types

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

---

## Type Invariants

The following invariants must hold for a valid EGF file:

1. `statistics.submission_count == len(grade_index.submission_ids) + len(grade_index.failed_ids)`
2. `statistics.graded_count == len(grade_index.submission_ids)`
3. `statistics.total_llm_calls == len(llm_call_index.call_ids)`
4. `for each grade_result: len(grade_result.grade_distribution) == source.max_grade + 1`
5. `for each grade_result: sum(grade_result.grade_distribution) ≈ 1.0` (tolerance: 0.0001)
6. `for each grade_result: 0 <= grade_result.grade <= source.max_grade`
7. `for each grade_result: all call_ids exist in llm_call_index.call_ids`
