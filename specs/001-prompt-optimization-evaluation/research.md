# Research: Prompt Pull, Optimization, and Evaluation Pipeline

All Technical Context fields in `plan.md` were resolvable directly from the
repository's `CLAUDE.md`, `requirements.txt`, and existing frozen source
(`src/utils.py`, `src/evaluate.py`, `src/metrics.py`) — no `NEEDS
CLARIFICATION` markers remained. This document instead records the design
decisions the plan depends on, so later phases don't re-derive them.

## 1. Second prompt-engineering technique (paired with mandatory Few-shot)

**Decision**: Role Prompting + Chain of Thought (CoT), combined.

**Rationale**: The task (turning a raw bug report into a well-formed Agile
User Story with acceptance criteria) is a structured-transformation task, not
a search/exploration task. Role Prompting anchors tone and vocabulary (a
Product Manager / Business Analyst persona keeps output business-value
framed rather than bug-fix framed — directly improving the Helpfulness and
Clarity metrics). CoT ("first identify the actor, the broken behavior, and
the desired outcome, then compose the story") improves Correctness/F1 by
forcing the model to extract the right entities before writing prose,
especially on the 3 "complex" dataset examples that bundle multiple issues.
Both are cheap to add (pure prompt text, no extra tool calls) and combine
additively with few-shot examples rather than conflicting with them.

**Alternatives considered**:
- *Tree of Thought*: overkill for a single-pass text transformation with no
  branching decision points to compare; would add latency/cost with no
  metric benefit.
- *Skeleton-of-Thought*: the output already has a fixed skeleton (Como/Quero/
  Para que + Acceptance Criteria); imposing a second, generic skeleton-first
  pass is redundant with that structure.
- *ReAct*: no external tools/actions exist in this pipeline (no search, no
  code execution) — ReAct's act/observe loop has nothing to act on here.

## 2. Prompt YAML shape for `bug_to_user_story_v2.yml`

**Decision**: Mirror `v1.yml`'s top-level shape (`bug_to_user_story_v2:` key
containing `description`, `system_prompt`, `user_prompt`, `version`,
`created_at`, `tags`) and add the two fields `validate_prompt_structure`
already expects: `techniques_applied` (list, >= 2 entries) is required by
`utils.py`; `description` and `system_prompt`/`version` are already required
there too. `user_prompt` is retained as its own field (distinct from
`system_prompt`, correcting `v1`'s duplication bug) so LangChain's
`ChatPromptTemplate` can be built as a real system+human message pair.

**Rationale**: Reusing the same top-level shape keeps `load_yaml`/`save_yaml`
(both frozen, generic) working unchanged, and keeps `push_prompts.py` able to
build a `ChatPromptTemplate.from_messages([("system", ...), ("human", ...)])`
directly from the two fields — satisfying spec FR-003's requirement to use
system vs. user prompt appropriately instead of concatenating the bug report
into both, as `v1` incorrectly does.

**Alternatives considered**:
- *Flat file with no top-level version key*: rejected — breaks the parallel
  structure with `v1.yml` that a reviewer would use for side-by-side diffing.
- *Separate files per prompt component (system.txt, examples.yml, ...)*:
  rejected — `validate_prompt_structure` and the pytest suite expect a single
  YAML document; splitting would require touching frozen `utils.py`.

## 3. Where few-shot examples live in the YAML

**Decision**: Embed 2-3 worked bug-report → user-story examples directly
inside the `system_prompt` string (as literal Markdown blocks), rather than
as a separate structured YAML list.

**Rationale**: `validate_prompt_structure`'s few-shot check (surfaced via
`tests/test_prompts.py:test_prompt_has_few_shot_examples`) is a text/keyword
check against `system_prompt` content, not a schema check against a separate
field — see Constitution Principle II (single source of truth in
`utils.py`). Keeping examples inline also means `hub.push` publishes one
coherent system prompt string that the LLM sees in a single context block,
which is the standard few-shot pattern for chat-style prompts.

**Alternatives considered**:
- *Separate `examples:` YAML list, interpolated into the prompt at push
  time*: rejected — adds templating logic that isn't required by any
  frozen validator, and risks the interpolation silently breaking
  `hub.push`'s serialization if a field is missing.

## 4. `push_prompts.py` validation strategy

**Decision**: `push_prompts.py`'s `validate_prompt(prompt_data)` becomes a
thin wrapper that calls `utils.validate_prompt_structure(prompt_data)` and
maps its `(is_valid, errors)` tuple straight through, printing the errors and
aborting the push (non-zero exit) if invalid.

**Rationale**: Constitution Principle II mandates a single source of
structural rules. `push_prompts.py`'s local `validate_prompt` function
skeleton exists only to be filled — not to hold new logic.

**Alternatives considered**:
- *Duplicate/extend the checks directly in `push_prompts.py`*: rejected —
  violates Principle II and would drift from what `pytest` enforces.

## 5. Publishing target name and visibility

**Decision**: `push_prompts.py` reads `USERNAME_LANGSMITH_HUB` from the
environment and calls `hub.push(f"{username}/bug_to_user_story_v2",
chat_prompt_template, new_repo_is_public=True, description=..., tags=[...,
*techniques_applied])`.

**Rationale**: Matches the spec's FR-004 (publish under the author's own
namespace, publicly, with metadata) and the challenge brief's explicit
naming convention. Failing fast when `USERNAME_LANGSMITH_HUB` is unset
(reusing `check_env_vars`, already used elsewhere in the codebase) avoids the
edge case of an ambiguous/incorrect push target.

**Alternatives considered**:
- *Hardcode a username*: rejected — not portable across students/forks, and
  the `.env` var already exists for exactly this purpose.

## 6. Rate-limit pacing for the Gemini free tier

**Decision**: No new pacing code is introduced in this feature — `metrics.py`
and `evaluate.py` are frozen and already issue calls sequentially (not
concurrently), which keeps every provider under 15 req/min by construction
for a 15-example run (45 judge calls + 15 answer calls ≈ 60 calls run
serially, well under the 1500/day cap and, at typical per-call latency,
naturally under 15/min too). If a 429 is ever hit in practice, the
documented mitigation is operational (re-run `evaluate.py`, or temporarily
switch `LLM_PROVIDER` to `openai`), not a code change to frozen files.

**Rationale**: Constitution Principle II forbids modifying `evaluate.py`/
`metrics.py`; the existing sequential-call design already satisfies the
spec's edge case requirement ("must be able to complete the full 15-example
evaluation without silently dropping examples") without further changes.

**Alternatives considered**:
- *Add `time.sleep` pacing inside `metrics.py`*: rejected outright — frozen
  file per Constitution II.

## 7. Test implementation approach for `tests/test_prompts.py`

**Decision**: Each of the 6 required tests loads
`prompts/bug_to_user_story_v2.yml` via the test file's existing
`load_prompts` helper, extracts the `bug_to_user_story_v2` entry, and asserts
against `validate_prompt_structure`'s output plus two direct field checks
that `validate_prompt_structure` doesn't itself cover at the granularity
the challenge names (persona-defined and format-mentioned), implemented as
simple substring/keyword checks on `system_prompt` (e.g., a role-indicating
phrase, and a mention of "Markdown" or "User Story").

**Rationale**: Keeps all 6 tests deterministic, network-free, and fast
(pure YAML + string checks), matching Constitution Principle III, while
still routing the core structural rules (required fields, few-shot presence,
no TODOs, technique count) through the one shared `validate_prompt_structure`
function.

**Alternatives considered**:
- *Call an LLM inside the tests to judge persona/format presence*: rejected
  — would make `pytest` slow, flaky, and credential-dependent, contradicting
  the fast local pre-check role Story 4 in the spec assigns to this suite.
