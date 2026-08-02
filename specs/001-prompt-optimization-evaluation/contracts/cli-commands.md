# Contract: CLI Commands

This project's only "interface" is a set of Python scripts invoked directly
and a pytest suite. Each command's inputs, outputs, and exit-code contract
are documented here so `pull_prompts.py` and `push_prompts.py` are
implemented to a defined behavior instead of ad hoc.

## `python src/pull_prompts.py`

**Purpose**: FR-001 — retrieve the frozen baseline prompt from the Hub and
persist it locally.

| Aspect | Contract |
|---|---|
| Inputs (env) | `LANGSMITH_API_KEY` (required) |
| Inputs (fixed) | Hub prompt name `leonanluppi/bug_to_user_story_v1` (hardcoded — this is the one specific baseline the challenge targets, not user-configurable) |
| Output | Writes `prompts/bug_to_user_story_v1.yml` via `utils.save_yaml`, preserving `system_prompt`, `user_prompt`, and any Hub-supplied metadata |
| Success | Prints a confirmation via `print_section_header` and returns exit code `0` |
| Failure | Missing/invalid `LANGSMITH_API_KEY`, network error, or prompt-not-found on the Hub → prints a clear, actionable error and returns non-zero; MUST NOT write a partial/empty YAML file |
| Idempotency | Re-running overwrites the local file with the current Hub content (no merge, no manual cleanup needed) |

## `python src/push_prompts.py`

**Purpose**: FR-004/FR-005 — validate and publish the optimized prompt.

| Aspect | Contract |
|---|---|
| Inputs (env) | `LANGSMITH_API_KEY`, `USERNAME_LANGSMITH_HUB` (both required) |
| Inputs (file) | `prompts/bug_to_user_story_v2.yml`, loaded via `utils.load_yaml` |
| Validation | Calls `utils.validate_prompt_structure` on the loaded prompt dict; on failure, prints every returned error string and exits non-zero **without** calling the Hub |
| Output (success) | Publishes `f"{username}/bug_to_user_story_v2"` to the Hub as a public repo (`new_repo_is_public=True`) via `langchain.hub.push`, attaching `description` and `tags` (including the declared `techniques_applied`) from the YAML; prints the resulting Hub URL/name and returns exit code `0` |
| Output (failure) | Any Hub/network error during push prints a clear error (mirroring the pattern already used in `evaluate.py`'s `pull_prompt_from_langsmith`) and returns non-zero |
| Side effects | None beyond the remote Hub publish — no local file is modified |

## `python src/evaluate.py` (frozen — documented for completeness only, not modified)

**Purpose**: FR-006/FR-007/FR-008/FR-009 — score the currently published `v2`
prompt against the fixed dataset.

| Aspect | Contract |
|---|---|
| Inputs (env) | `LANGSMITH_API_KEY`, `LLM_PROVIDER`, plus the matching provider API key |
| Inputs (fixed) | `datasets/bug_to_user_story.jsonl`; pulls `f"{USERNAME_LANGSMITH_HUB}/bug_to_user_story_v2"` fresh from the Hub — never reads the local YAML |
| Output | Console report with per-metric scores (Helpfulness, Correctness, F1-Score, Clarity, Precision), an OK/FAIL flag per metric against the 0.8 threshold, and an overall APROVADO/REPROVADO verdict that requires **all** 5 metrics `>= 0.8` |
| Exit code | `0` if the (only) evaluated prompt passes all 5 metrics, `1` otherwise (including "no prompt evaluated" and missing-env-var cases) |

## `pytest tests/test_prompts.py`

**Purpose**: FR-010 — fast, local, network-free structural pre-check.

| Aspect | Contract |
|---|---|
| Inputs | `prompts/bug_to_user_story_v2.yml` only — no network, no `.env` requirement beyond what `python-dotenv` loads harmlessly if absent |
| Tests (6, all required) | `test_prompt_has_system_prompt`, `test_prompt_has_role_definition`, `test_prompt_mentions_format`, `test_prompt_has_few_shot_examples`, `test_prompt_no_todos`, `test_minimum_techniques` |
| Pass condition | All 6 tests green; each test asserts against `validate_prompt_structure`'s result and/or direct field checks on the loaded YAML dict — no test re-implements Hub calls or LLM judging |
| Exit code | Standard pytest convention: `0` if all tests pass, non-zero otherwise |
