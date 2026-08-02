# Implementation Plan: Prompt Pull, Optimization, and Evaluation Pipeline

**Branch**: `develop` | **Date**: 2026-07-28 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-prompt-optimization-evaluation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Build a small Python script pipeline that pulls the low-quality baseline prompt
`leonanluppi/bug_to_user_story_v1` from the LangSmith Prompt Hub, lets the author
hand-write an optimized `bug_to_user_story_v2` prompt (few-shot mandatory + at
least one of CoT/ToT/Skeleton-of-Thought/ReAct/Role Prompting), publishes that
optimized version back to the Hub as a public, versioned, metadata-tagged
artifact, and then runs the existing (frozen) `evaluate.py`/`metrics.py`
LLM-as-judge harness against the fixed 15-example dataset until all 5 metrics
(Helpfulness, Correctness, F1-Score, Clarity, Precision) score `>= 0.8`. The
technical approach implements the two currently-empty script bodies
(`src/pull_prompts.py`, `src/push_prompts.py`), the 6 required tests in
`tests/test_prompts.py` (all reusing `src/utils.py:validate_prompt_structure`),
and authors `prompts/bug_to_user_story_v2.yml` from scratch — iterating the
edit → push → evaluate loop until the pass gate is met, then documenting the
journey in `README.md`.

## Technical Context

**Language/Version**: Python 3.9+ (existing `venv`-based project; no version bump needed)

**Primary Dependencies**: `langchain==0.3.13`, `langchain-core==0.3.28`, `langchain-community==0.3.13`, `langsmith==0.2.7`, `langchain-openai==0.2.14`, `langchain-google-genai==2.0.8`, `python-dotenv==1.0.1`, `pyyaml==6.0.2`, `pydantic==2.10.4`, `pytest==8.3.4` (all already pinned in `requirements.txt` — no new dependencies required)

**Storage**: No database. Flat files only: YAML prompt files (`prompts/*.yml`), a fixed JSONL dataset (`datasets/bug_to_user_story.jsonl`), plus remote state on the LangSmith Prompt Hub (published prompt versions) and a LangSmith-managed evaluation dataset (`{LANGSMITH_PROJECT}-eval`)

**Testing**: `pytest tests/test_prompts.py` for fast, network-free structural validation (6 required tests); `python src/evaluate.py` for the authoritative, network-dependent LLM-as-judge scoring gate (not a substitute for pytest, and not itself modifiable)

**Target Platform**: Local developer machine (macOS/Linux/Windows) via `venv`; scripts invoked directly with `python src/<script>.py`

**Project Type**: Single project — CLI/script pipeline, no web or mobile component (per Constitution Principle I: script-only backend, no UI layer)

**Performance Goals**: Not throughput-oriented. Operational goal: complete one full 15-example evaluation run (15 examples × 3 base judge calls = 45 LLM calls, plus 15 answer-generation calls) within the constraints of whichever provider is configured — comfortably under OpenAI's cost budget (~$1-5 total) or paced to stay under Gemini free-tier limits (15 req/min, 1500 req/day)

**Constraints**:
- No UI, server process, or frontend dependency may be introduced (Constitution I)
- `prompts/bug_to_user_story_v1.yml`, `src/evaluate.py`, `src/metrics.py`, `src/utils.py`, `datasets/bug_to_user_story.jsonl` are frozen and MUST NOT be edited (Constitution II)
- All prompt-structure validation MUST route through `src/utils.py:validate_prompt_structure` — no duplicated/ad hoc rules in `push_prompts.py` or `tests/test_prompts.py` (Constitution II, III)
- No prompt change is "done" without a fresh `push_prompts.py` → `evaluate.py` cycle confirming all 5 metrics `>= 0.8` (Constitution IV)
- No credential may be committed; `.env` only, `.env.example` stays valueless (Constitution V)

**Scale/Scope**: 15 fixed dataset examples (5 simple / 7 medium / 3 complex); 2 prompt versions in play (`v1` frozen baseline, `v2` iterated ~3-5 rounds); 5 scored metrics per evaluation run; single local user, no concurrency concerns

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status |
|---|---|---|
| I. Script-Only Backend, No UI Layer | Plan introduces no server, HTTP endpoint, or frontend — only `python src/*.py` scripts and `pytest` | PASS |
| II. Single Source of Structural Validation & Frozen Artifacts | `pull_prompts.py`, `push_prompts.py`, and `tests/test_prompts.py` all call `validate_prompt_structure` rather than reimplementing checks; `v1.yml`, `evaluate.py`, `metrics.py`, `utils.py`, and the dataset are left untouched by this plan | PASS |
| III. Test-First Structural Validation (NON-NEGOTIABLE) | `tests/test_prompts.py`'s 6 tests are implemented against `validate_prompt_structure` and `prompts/bug_to_user_story_v2.yml` before the prompt is considered complete | PASS |
| IV. Mandatory Full-Cycle Evaluation Gate | Plan's iteration loop is edit → `push_prompts.py` → `evaluate.py` → check all 5 metrics `>= 0.8`, repeated (3-5 rounds expected) until the gate clears | PASS |
| V. Credential Isolation & Synthetic-Data-Only | No credentials are hardcoded anywhere in the plan; `.env` (git-ignored) is the only credential source; dataset remains synthetic/fixed | PASS |

No violations to justify — Complexity Tracking section is not needed.

**Post-Phase 1 re-check**: `research.md`, `data-model.md`, and `contracts/*`
introduce no new dependencies, no new files outside the existing
`prompts/src/tests` layout, and no duplicated validation logic — all 5
principles remain PASS after design.

## Project Structure

### Documentation (this feature)

```text
specs/001-prompt-optimization-evaluation/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── prompt-yaml-schema.md
│   └── cli-commands.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
prompts/
├── bug_to_user_story_v1.yml   # FROZEN — baseline, do not edit
└── bug_to_user_story_v2.yml   # TO AUTHOR — optimized prompt (this feature's main deliverable)

datasets/
└── bug_to_user_story.jsonl    # FROZEN — 15 fixed examples, do not edit

src/
├── pull_prompts.py     # TO IMPLEMENT — hub.pull(leonanluppi/bug_to_user_story_v1) → save_yaml
├── push_prompts.py     # TO IMPLEMENT — load_yaml → validate_prompt_structure → hub.push (public)
├── evaluate.py          # FROZEN — complete, do not modify
├── metrics.py           # FROZEN — complete, do not modify
└── utils.py             # FROZEN — complete, do not modify (validate_prompt_structure lives here)

tests/
└── test_prompts.py      # TO IMPLEMENT — 6 tests, all built on utils.validate_prompt_structure

README.md                # TO UPDATE — techniques applied, results, how-to-run
.env / .env.example      # .env is local-only (git-ignored); .env.example stays valueless
```

**Structure Decision**: This is a single, flat Python script project — no `models/services/api` layering and no frontend/backend split apply. The existing repository layout (`prompts/`, `datasets/`, `src/`, `tests/`) is retained as-is; this feature only fills in the two empty script bodies, writes the new `bug_to_user_story_v2.yml`, implements the 6 pytest tests, and updates `README.md`. No new files or directories outside this structure are introduced.

## Complexity Tracking

> Not applicable — Constitution Check reported no violations.
