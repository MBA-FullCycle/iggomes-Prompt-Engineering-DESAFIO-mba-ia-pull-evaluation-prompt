# Quickstart: Validating the Prompt Pipeline End-to-End

This is a runnable validation guide, not implementation code. It proves the
feature works by exercising the real CLI contracts in
[`contracts/cli-commands.md`](./contracts/cli-commands.md) against the real
YAML contract in [`contracts/prompt-yaml-schema.md`](./contracts/prompt-yaml-schema.md).

## Prerequisites

- Python 3.9+ and the project's `venv` set up per the repository `README.md`
  / `CLAUDE.md` Setup section (`python3 -m venv venv && source venv/bin/activate
  && pip install -r requirements.txt`).
- `.env` populated from `.env.example` with a valid `LANGSMITH_API_KEY`,
  `USERNAME_LANGSMITH_HUB`, `LLM_PROVIDER`, and the matching provider key
  (`OPENAI_API_KEY` or `GOOGLE_API_KEY`).
- `src/pull_prompts.py` and `src/push_prompts.py` implemented, and
  `prompts/bug_to_user_story_v2.yml` authored per the schema contract.
- `tests/test_prompts.py`'s 6 tests implemented per the CLI contract.

## Step 1 — Retrieve the baseline (validates User Story 1)

```bash
python src/pull_prompts.py
```

**Expected outcome**: `prompts/bug_to_user_story_v1.yml` exists (or is
refreshed) locally, and its content matches what is published at
`leonanluppi/bug_to_user_story_v1` on the LangSmith Hub. Command exits `0`.

## Step 2 — Fast local structural check (validates User Story 4)

```bash
pytest tests/test_prompts.py -v
```

**Expected outcome**: All 6 tests pass, with zero network calls. If any
fail, fix `prompts/bug_to_user_story_v2.yml` before proceeding — do not
spend a publish/evaluate cycle on a structurally broken file.

## Step 3 — Publish the optimized prompt (validates User Story 2)

```bash
python src/push_prompts.py
```

**Expected outcome**: Console confirms the prompt was validated and
published to `{USERNAME_LANGSMITH_HUB}/bug_to_user_story_v2` as a public,
tagged version. Visiting `https://smith.langchain.com/prompts` shows the new
version with its `techniques_applied` reflected in its tags/description.
Command exits `0`. If validation fails, the console lists every missing
structural element and nothing is published.

## Step 4 — Evaluate against the fixed dataset (validates User Story 3)

```bash
python src/evaluate.py
```

**Expected outcome**: A report showing all 15 dataset examples processed,
with Helpfulness, Correctness, F1-Score, Clarity, and Precision each printed
with a numeric score and an OK/FAIL flag against the 0.8 threshold, followed by an
overall APROVADO (only if all 5 are OK) or REPROVADO (naming every failing
metric) verdict.

## Step 5 — Iterate until approved (validates User Story 5)

Repeat Steps 2-4 after each edit to `prompts/bug_to_user_story_v2.yml`,
expecting 3-5 rounds total (per spec Assumptions). After the final passing
run:

- Confirm in the LangSmith dashboard that the evaluation project shows
  traced runs for at least 3 of the 15 examples.
- Update `README.md` with the techniques applied, rationale, before/after
  (`v1` vs `v2`) score comparison, and the public dashboard link —
  satisfying SC-005.

## Success signal (ties back to spec Success Criteria)

- SC-001: Step 4's final run shows all 5 metrics `>= 0.8`.
- SC-002: Step 1 completes in under a minute.
- SC-003: One Steps 2→4 loop completes in a few minutes of active work
  (excluding provider rate-limit waits).
- SC-004: Step 2 is 100% green before the final Step 3/4 run, with no
  network access used.
- SC-006: Step 4's console output accounts for all 15 examples; the
  LangSmith dashboard shows detailed traces for at least 3.
