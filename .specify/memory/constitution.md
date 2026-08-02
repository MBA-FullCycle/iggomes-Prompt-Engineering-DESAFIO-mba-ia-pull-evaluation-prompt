<!--
Sync Impact Report
- Version change: (none) → 1.0.0 (initial ratification)
- Modified principles: n/a (first adoption)
- Added sections:
  - Core Principles: I. Script-Only Backend (No UI Layer); II. Single Source of Structural
    Validation & Frozen Artifacts; III. Test-First Structural Validation (NON-NEGOTIABLE);
    IV. Mandatory Full-Cycle Evaluation Gate; V. Credential Isolation & Synthetic-Data-Only
  - Technology Stack & Architecture Constraints
  - Development Workflow & Prompt Versioning
  - Governance
- Removed sections: none (initial creation from template)
- Templates requiring updates:
  - ✅ .specify/templates/plan-template.md (generic Constitution Check gate, derives from this file — no edit needed)
  - ✅ .specify/templates/spec-template.md (no constitution-specific references — no edit needed)
  - ✅ .specify/templates/tasks-template.md (no constitution-specific references — no edit needed)
  - ⚠ README.md / docs/quickstart.md — not present in repo; no action taken
- Follow-up TODOs: none
-->

# Bug-to-User-Story Prompt Evaluation Pipeline Constitution

## Core Principles

### I. Script-Only Backend, No UI Layer
This project MUST remain a script-based Python pipeline. No graphical interface, web
server, HTTP API endpoint, or frontend dependency (framework, bundler, static assets)
MAY be introduced. All functionality MUST be reachable by running a Python script
directly (`python src/*.py`) or via `pytest`. Any proposal that adds a UI, a server
process, or a frontend build step is out of scope and MUST be rejected.

**Rationale**: The project's deliverable is a prompt-engineering pipeline for an MBA
challenge, not an application. Keeping the surface to scripts + prompts + dataset +
evaluation avoids scope creep and keeps the evaluation loop fast and inspectable.

### II. Single Source of Structural Validation & Frozen Artifacts
`src/utils.py:validate_prompt_structure` is the only place prompt-structure rules
(persona/role present, few-shot examples present, no leftover `[TODO]` markers,
required YAML fields, minimum technique count) MAY be defined. No other module,
test, or script may duplicate or reimplement these rules — they MUST call into this
function. The following files are frozen and MUST NOT be edited by any change:
`prompts/bug_to_user_story_v1.yml`, `src/evaluate.py`, `src/metrics.py`,
`src/utils.py`, `datasets/bug_to_user_story.jsonl`.

**Rationale**: `v1.yml` is the intentionally bad baseline the challenge requires
contrasting against; `evaluate.py`, `metrics.py`, and `utils.py` are the graded
evaluation harness; the dataset is fixed for reproducible scoring. Duplicated
validation logic would drift and silently diverge from what `pytest` and
`push_prompts.py` actually enforce.

### III. Test-First Structural Validation (NON-NEGOTIABLE)
`tests/test_prompts.py` MUST pass before any prompt change is considered complete.
It MUST assert, at minimum: `system_prompt` is present, persona/role is defined,
Markdown/User-Story output format is required, few-shot examples are present, no
`[TODO]` markers remain, and at least 2 prompt-engineering techniques are listed in
`techniques_applied`. Tests are written against `prompts/bug_to_user_story_v2.yml`
using `validate_prompt_structure` (Principle II) — never against ad hoc,
hand-rolled checks.

**Rationale**: Structural regressions (a missing example, a stray `[TODO]`, an
undocumented technique) are cheap to catch locally and expensive to discover only
after a Hub push and a full LLM-judge evaluation run.

### IV. Mandatory Full-Cycle Evaluation Gate
No prompt change is valid until it has completed the full cycle: edit
`prompts/bug_to_user_story_v2.yml` → `python src/push_prompts.py` → `python
src/evaluate.py` → confirm all 5 metrics (Helpfulness, Correctness, F1-Score,
Clarity, Precision) score `>= 0.8`. `evaluate.py` always scores whatever is
currently published on the Hub, never the local YAML directly, so a push MUST
precede every evaluation run. A change that passes structural tests but has not
cleared this evaluation gate MUST NOT be described as done.

**Rationale**: The challenge's pass condition is defined entirely by the 5-metric
LLM-as-judge threshold, not by structural correctness alone. Skipping the push step
silently evaluates stale content and produces misleading results.

### V. Credential Isolation & Synthetic-Data-Only
No API key (LangSmith, OpenAI, or Google) MAY be committed to the repository.
Credentials MUST be supplied only via a local `.env`, with `.env.example` kept as a
template containing no real values. `datasets/bug_to_user_story.jsonl` is fixed,
synthetic test data; no change may introduce collection, logging, or storage of
real end-user data or PII anywhere in the pipeline — bug-report inputs are always
treated as test fixtures, never as production data.

**Rationale**: This is a public/shared coursework repository with no real users;
the only realistic risk is credential leakage or an unintentional shift toward
treating pipeline inputs as if they were live user data.

## Technology Stack & Architecture Constraints

- Language/runtime: Python 3, managed via `venv` and `requirements.txt`. No other
  language runtime or package manager may be introduced.
- Prompt orchestration: LangChain, with prompts pulled from and pushed to the
  LangSmith Prompt Hub as versioned YAML (`bug_to_user_story_v1.yml`,
  `bug_to_user_story_v2.yml`, ...).
- LLM providers: exactly two interchangeable providers, selected via the
  `LLM_PROVIDER` environment variable — `openai` (`ChatOpenAI`, `gpt-4o-mini` to
  answer, `gpt-4o` to judge) and `google` (`ChatGoogleGenerativeAI`,
  `gemini-2.5-flash` for both roles). Only one provider's `.env` block may be
  uncommented at a time. Adding a third provider or hardcoding a provider choice
  outside `LLM_PROVIDER` is out of scope unless the user explicitly requests it.
- No formal build or lint step exists or should be added; correctness is verified
  via `pytest` and the `evaluate.py` scoring run.
- Prompt version files MUST follow the `_v1`, `_v2`, ... suffix convention, and
  every version beyond `v1` MUST declare its applied prompt-engineering techniques
  in the `techniques_applied` YAML field (minimum 2 entries, few-shot mandatory
  plus at least one of CoT/ToT/Skeleton-of-Thought/ReAct/Role Prompting).

## Development Workflow & Prompt Versioning

- The only valid iteration loop for prompt changes is: edit
  `prompts/bug_to_user_story_v2.yml` → `python src/push_prompts.py` → `python
  src/evaluate.py` → repeat until all 5 metrics pass. Do not report a prompt
  change as validated without a fresh `evaluate.py` run reflecting that change.
- Every published prompt version MUST render its output as Markdown following the
  Agile User Story structure ("Como / Quero / Para que") with explicit acceptance
  criteria — this is the pipeline's only "visual" output contract, standing in
  for UI/accessibility guidelines that do not apply to this project (see
  Principle I).
- Structural changes to `tests/test_prompts.py` must keep reusing
  `validate_prompt_structure` (Principle II) rather than introducing parallel
  assertions.

## Governance

This constitution supersedes ad hoc conventions for this repository. Amendments
require: (1) a documented rationale for the change, (2) an update to this file
following the Sync Impact Report format prepended as an HTML comment, and (3) a
check of `.specify/templates/*.md` and any `speckit.*`/`speckit-*` command or
skill definitions for now-outdated references. Versioning follows semantic
versioning: MAJOR for backward-incompatible principle removals or redefinitions,
MINOR for new principles or materially expanded guidance, PATCH for clarifications
and wording fixes. All prompt/code changes must be checked against these
principles before being considered complete; complexity or scope beyond what is
described here (e.g., a UI, a new LLM provider, duplicated validation logic) must
be explicitly justified against Principles I and II or rejected. Use `CLAUDE.md`
for day-to-day runtime development guidance; this constitution governs when the
two would ever conflict.

**Version**: 1.0.0 | **Ratified**: 2026-07-28 | **Last Amended**: 2026-07-28
