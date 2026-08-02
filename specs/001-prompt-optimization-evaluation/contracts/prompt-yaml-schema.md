# Contract: Prompt YAML Schema

This is the schema every `prompts/*.yml` file (specifically the new
`bug_to_user_story_v2.yml` this feature authors) must satisfy so that
`src/utils.py:load_yaml` / `save_yaml`, `src/utils.py:validate_prompt_structure`,
`src/push_prompts.py`, and `tests/test_prompts.py` can all consume it without
modification (none of those files may change their expected shape — they are
either frozen or must reuse the frozen validator).

## Shape

```yaml
bug_to_user_story_v2:               # top-level key = "<dataset_task>_<version>"
  description: string               # required, non-empty
  system_prompt: |                  # required, non-empty, multiline
    ...persona, rules, embedded few-shot examples, edge-case guidance...
  user_prompt: "{bug_report}"        # required; template string, distinct from system_prompt
  version: "v2"                     # required
  techniques_applied:                # required, list, len >= 2
    - "few-shot"
    - "role-prompting"               # or cot / tot / skeleton-of-thought / react
  created_at: "YYYY-MM-DD"          # optional metadata
  tags:                              # optional, used as Hub tags
    - "bug-analysis"
    - "user-story"
```

## Field contracts

| Field | Producer | Consumer(s) | Contract |
|---|---|---|---|
| `description` | human author | `push_prompts.py` (Hub metadata), `validate_prompt_structure` | Non-empty string; becomes the Hub listing's description |
| `system_prompt` | human author | `push_prompts.py` (→ `ChatPromptTemplate` system message), `validate_prompt_structure`, `tests/test_prompts.py` | Non-empty; MUST NOT contain the literal substring `TODO`; MUST reference a persona (e.g. "Você é um Product Manager"); MUST reference the required output format ("Markdown" and/or "User Story"); MUST contain at least one worked input/output example |
| `user_prompt` | human author | `push_prompts.py` (→ `ChatPromptTemplate` human message) | Non-empty; templated on `{bug_report}`; kept distinct from `system_prompt` |
| `version` | human author | `validate_prompt_structure`, Hub metadata | Non-empty string, e.g. `"v2"` |
| `techniques_applied` | human author | `validate_prompt_structure`, `tests/test_prompts.py::test_minimum_techniques`, `push_prompts.py` (→ Hub tags) | List with `len >= 2`; must include `"few-shot"` |
| `tags` | human author | `push_prompts.py` (→ Hub tags) | Optional list of short strings |
| `created_at` | human author | none (display only) | Optional |

## Invariants (enforced by `validate_prompt_structure`, called from both
`push_prompts.py` and `tests/test_prompts.py` — never re-implemented)

1. `description`, `system_prompt`, `version` keys are present.
2. `system_prompt.strip()` is non-empty.
3. `"TODO"` does not appear anywhere in `system_prompt`.
4. `len(techniques_applied) >= 2`.

## Non-goals

- No JSON Schema / Pydantic model is introduced for this file — the existing
  `dict`-based `validate_prompt_structure` contract is the single source of
  truth (Constitution Principle II) and this document describes it, it does
  not replace it.
