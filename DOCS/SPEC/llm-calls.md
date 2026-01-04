# EGF LLM Call Records

This document defines the structure of LLM call records. For type definitions, see [types.md](types.md). For an overview, see [SPEC.md](../SPEC.md).

---

## Index File

The file `llm_calls/_index.json` lists all LLM call IDs present in the directory.

```json
{
  "call_ids": ["call_001", "call_002", "call_003"]
}
```

The length of call_ids must equal total_llm_calls in the manifest.

---

## Call Record

Each file `llm_calls/{call_id}.json` contains a single LLM call that contributed to grading outcomes.

Only successful calls that produced usable results are recorded. Transient failures (e.g., 429 rate limits) that were retried successfully are not logged.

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

---

## Field Definitions

**call_id** (CallId): Unique identifier for this call. Must match the filename and be unique across all calls.

**timestamp** (UnixMillis): Unix millisecond timestamp when the call was initiated.

**model** (string): Full model identifier string.

**parameters.temperature** (number): Sampling temperature.

**parameters.max_tokens** (number): Maximum tokens in response.

**parameters.top_p** (number, optional): Nucleus sampling parameter.

Additional parameters may be included as needed.

**input.system** (string, optional): System prompt (if applicable).

**input.messages** (Message[]): Array of message objects with role and content.

**output.content** (string): The complete response text.

**output.stop_reason** (string): Why generation stopped (e.g., "end_turn", "max_tokens", "stop_sequence").

**usage.input_tokens** (number): Tokens in the input.

**usage.output_tokens** (number): Tokens in the output.

**usage.latency_ms** (number): Round-trip time in milliseconds.

---

## Extensions

The `parameters` and `usage` objects are open for extension. Implementations may include additional provider-specific fields:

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
