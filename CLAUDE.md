# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project purpose

This is an MBA course challenge (Prompt Engineering) that pulls a low-quality prompt from the LangSmith Prompt Hub, refactors it using prompt-engineering techniques (few-shot is mandatory, plus at least one of CoT/ToT/Skeleton-of-Thought/ReAct/Role Prompting), pushes the optimized version back to the Hub, and evaluates it with an LLM-as-judge pipeline. The task: transform a bug report into a well-formed Agile User Story. All 5 metrics (Helpfulness, Correctness, F1-Score, Clarity, Precision) must score >= 0.8.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in credentials
```

Required `.env` vars: `LANGSMITH_API_KEY`, `USERNAME_LANGSMITH_HUB` (find via the padlock icon on a published Hub prompt), `LLM_PROVIDER` (`openai` or `google`), plus `OPENAI_API_KEY` or `GOOGLE_API_KEY` depending on provider. `LLM_MODEL` is the model that answers; `EVAL_MODEL` is the model used as judge (should generally be a stronger model than `LLM_MODEL`).

## Commands

```bash
python src/pull_prompts.py     # pulls leonanluppi/bug_to_user_story_v1 from the Hub, saves to prompts/bug_to_user_story_v1.yml
python src/push_prompts.py     # reads prompts/bug_to_user_story_v2.yml, pushes as {USERNAME_LANGSMITH_HUB}/bug_to_user_story_v2 (public)
python src/evaluate.py         # pulls the v2 prompt from the Hub (not from the local YAML), runs it against the dataset, scores it, prints pass/fail
pytest tests/test_prompts.py -v
```

There is no lint/build step; this is a small script-based Python project.

**Iteration loop**: edit `prompts/bug_to_user_story_v2.yml` → `push_prompts.py` → `evaluate.py` → repeat. `evaluate.py` always evaluates whatever is currently published on the Hub, so a push is required before every evaluation run for changes to take effect.

## Architecture

- **`prompts/bug_to_user_story_v1.yml`** — the intentionally bad starting prompt (do not edit): duplicates `{bug_report}` across system and user prompt, no persona, no examples, vague instructions.
- **`prompts/bug_to_user_story_v2.yml`** — the optimized prompt to author. Needs `description`, `system_prompt`, `user_prompt`, `version`, and `techniques_applied` (list, minimum 2 entries) fields; `src/utils.py:validate_prompt_structure` enforces these plus "no leftover TODOs" — both `push_prompts.py` and the pytest suite should validate against this same structure.
- **`src/pull_prompts.py`** / **`src/push_prompts.py`** — thin wrappers around `langchain.hub.pull` / Hub push; skeletons only, function bodies need implementing.
- **`src/evaluate.py`** — complete, do not modify. Flow: load `datasets/bug_to_user_story.jsonl` → create/reuse a LangSmith dataset named `{LANGSMITH_PROJECT}-eval` → pull the `{username}/bug_to_user_story_v2` prompt from the Hub → run it over every example → score each example with the 3 base LLM-as-judge metrics from `metrics.py` → derive 2 more metrics → print a pass/fail report (threshold 0.8 on every metric, not just the average).
  - `helpfulness = (clarity + precision) / 2`
  - `correctness = (f1_score + precision) / 2`
- **`src/metrics.py`** — complete, do not modify. Implements LLM-as-judge metrics: `evaluate_f1_score`, `evaluate_clarity`, `evaluate_precision` (the 3 base metrics actually wired into `evaluate.py`), plus 4 bug-to-user-story-specific metrics (`evaluate_tone_score`, `evaluate_acceptance_criteria_score`, `evaluate_user_story_format_score`, `evaluate_completeness_score`) that exist for local experimentation but aren't part of the required scoring pipeline. Each metric sends a rubric prompt to the eval LLM and parses a JSON `{"score": ..., "reasoning": ...}` response via `extract_json_from_response`.
- **`src/utils.py`** — complete, do not modify. Shared YAML I/O, env var checks, and `get_llm()`/`get_eval_llm()` which build a `ChatOpenAI` or `ChatGoogleGenerativeAI` instance based on `LLM_PROVIDER` (`get_eval_llm` always uses `EVAL_MODEL` regardless of what `LLM_MODEL` is set to).
- **`datasets/bug_to_user_story.jsonl`** — 15 fixed bug-report → reference-user-story examples (5 simple, 7 medium, 3 complex); do not alter.
- **`tests/test_prompts.py`** — 6 required tests (skeletons with `pass` bodies to implement) that load `prompts/bug_to_user_story_v2.yml` and assert on structure: system_prompt present, persona/role defined, format (Markdown/User Story) required, few-shot examples present, no `[TODO]` markers left, at least 2 techniques listed in metadata. `src/utils.validate_prompt_structure` already implements most of this logic and can be reused directly.

## Provider-specific notes

`LLM_PROVIDER=google` uses `gemini-2.5-flash` for both roles (free tier: 15 req/min, 1500 req/day — evaluating 15 dataset examples with 3 judge calls each can hit rate limits, consider spacing calls). `LLM_PROVIDER=openai` uses `gpt-4o-mini` to answer and `gpt-4o` to judge. Only one provider's block should be uncommented in `.env` at a time.
