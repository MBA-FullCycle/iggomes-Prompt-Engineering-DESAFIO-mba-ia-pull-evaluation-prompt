# Data Model: Prompt Pull, Optimization, and Evaluation Pipeline

This is a flat-file pipeline, not a database-backed system — "entities" here
are the shapes of the YAML/JSONL/in-memory structures the scripts read and
write. Field names and types match what the frozen `src/utils.py`,
`src/evaluate.py`, and `src/metrics.py` already expect.

## Prompt Version

Represents one YAML prompt document (`bug_to_user_story_v1` or `_v2`),
whether read locally or serialized to/from the Hub.

| Field | Type | Required | Notes |
|---|---|---|---|
| `description` | string | yes | One-line summary of the prompt's purpose |
| `system_prompt` | string (multiline) | yes | Persona, rules, format contract, embedded few-shot examples, edge-case guidance |
| `user_prompt` | string | yes | Template referencing `{bug_report}`; distinct from `system_prompt` (fixes v1's duplication bug) |
| `version` | string | yes | e.g. `"v2"` |
| `techniques_applied` | list[string] | yes for v2+ | Minimum 2 entries; must include `"few-shot"` plus at least one of `cot`/`tot`/`skeleton-of-thought`/`react`/`role-prompting` |
| `created_at` | string (date) | no | Metadata only, not validated |
| `tags` | list[string] | no | Used as Hub tags at push time |

**Validation rules** (enforced solely by `src/utils.py:validate_prompt_structure`,
per Constitution Principle II):
- `description`, `system_prompt`, `version` keys must be present.
- `system_prompt` must be non-empty after stripping whitespace.
- `system_prompt` must not contain the literal substring `TODO`.
- `techniques_applied` must have `len(...) >= 2`.

**State/lifecycle**: `v1` is immutable (frozen). `v2` moves through
`draft (local YAML)` → `published (on Hub, public)` → `evaluated (scored by
evaluate.py)`, and can cycle back to `draft` for another iteration. There is
no `v3`+ in scope for this feature.

## Bug Report Example

One line of the fixed `datasets/bug_to_user_story.jsonl` (frozen, read-only).

| Field | Type | Notes |
|---|---|---|
| `inputs.bug_report` | string | Raw bug report text fed to the prompt as `{bug_report}` |
| `outputs.reference` | string | Ground-truth user story used by the judge metrics as the comparison target |
| (implicit) complexity tier | simple / medium / complex | Not a separate field — a property of the 15 examples as a set (5/7/3 split); informs which examples stress edge-case handling in the optimized prompt |

## Evaluation Run

The in-memory/console result of one `python src/evaluate.py` execution
against one published prompt version. Not persisted locally as a file beyond
what `evaluate.py` already prints and what LangSmith stores remotely.

| Field | Type | Notes |
|---|---|---|
| `prompt_name` | string | e.g. `"{username}/bug_to_user_story_v2"` |
| `scores` | dict[str, float] | Keys: `helpfulness`, `correctness`, `f1_score`, `clarity`, `precision`; values in `[0, 1]` |
| `passed` | bool | `True` only if every value in `scores` is `>= 0.8` (per-metric gate, not average — Constitution IV / spec FR-009) |

## Metric Score

One named metric's result for a single evaluated example, before averaging.

| Field | Type | Notes |
|---|---|---|
| `score` | float | `[0.0, 1.0]`, rounded to 4 decimals by `metrics.py` |
| `reasoning` | string | Judge LLM's short rationale (surfaced for tracing/debugging, not itself scored) |
| `precision` / `recall` | float | Only present on the F1-Score metric's raw result, prior to being combined into `f1_score` |

## Relationships

```text
Prompt Version (v1, frozen) ──inspected-to-inform──> Prompt Version (v2, authored)
Prompt Version (v2) ──published-to──> LangSmith Hub (public, versioned)
LangSmith Hub (v2) ──pulled-and-run-against──> Bug Report Example (x15)
  └─ produces ─> Metric Score (x5 metrics x15 examples) ──aggregated-into──> Evaluation Run
Evaluation Run ──gates──> "done" status for this feature (Constitution IV)
```
