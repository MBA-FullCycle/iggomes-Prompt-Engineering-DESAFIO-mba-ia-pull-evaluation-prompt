# Tasks: Prompt Pull, Optimization, and Evaluation Pipeline

**Input**: Design documents from `/specs/001-prompt-optimization-evaluation/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: `tests/test_prompts.py`'s 6 tests are an explicit, required deliverable of this feature (spec FR-010, User Story 4, Constitution Principle III) — they are included below as User Story 4's own implementation work, not as pre-implementation TDD gates for the other stories.

**Organization**: Tasks are grouped by user story (from `spec.md`) to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1-US5)
- Include exact file paths in descriptions

## Path Conventions

Single project, flat script layout (see `plan.md` Project Structure): `prompts/`, `src/`, `tests/`, `datasets/` at repository root. No `backend/`/`frontend/` split applies.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Local environment ready to run any of the project's scripts or tests

- [X] T001 Create and activate the Python virtual environment and install pinned dependencies: `python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt` (repo root) — done with `/opt/homebrew/bin/python3.13` (the system default `python3` is 3.14, which is too new for `pydantic-core`'s pinned build; 3.13 satisfies the project's ">=3.9" requirement and installs cleanly)
- [~] T002 [P] Copy `.env.example` to `.env` and fill in `LANGSMITH_API_KEY`, `USERNAME_LANGSMITH_HUB`, `LLM_PROVIDER`, and the matching `OPENAI_API_KEY`/`GOOGLE_API_KEY` plus `LLM_MODEL`/`EVAL_MODEL`, leaving only one provider's block uncommented — `.env` created from the template; **actual credential values still need to be filled in by the user**, since only they hold those secrets
- [X] T003 [P] Read `prompts/bug_to_user_story_v1.yml` and `datasets/bug_to_user_story.jsonl` and note the baseline prompt's concrete weaknesses (duplicated `{bug_report}`, no persona, no examples, vague instructions) to inform the Phase 2 draft — no file changes, analysis only — confirmed: 15 examples (5 simple/7 medium/3 complex per metadata), `v1.yml` duplicates `{bug_report}` in both system and user prompt, has no persona and no examples, matching `research.md`'s decisions

**Checkpoint**: `venv` active and dependencies installed; `.env` file exists but needs the user's real credential values before any Hub/LLM-touching script (T005+) can run; baseline weaknesses understood

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Produce the one artifact every downstream user story (US2, US3, US4, US5) needs to exist before it can be pushed, evaluated, tested, or documented

**CRITICAL**: No work in US2, US3, US4, or US5 can start until this phase is complete. US1 does not depend on this phase and may be done in parallel with it.

- [X] T004 Author the initial structurally-valid draft of `prompts/bug_to_user_story_v2.yml` per [contracts/prompt-yaml-schema.md](./contracts/prompt-yaml-schema.md): `description`, `system_prompt` (persona/role, explicit behavioral rules, 2-3 embedded few-shot input/output examples, edge-case handling guidance, a Markdown/User-Story format requirement), a distinct `user_prompt` templated on `{bug_report}`, `version: "v2"`, `techniques_applied` listing at least `few-shot`, `role-prompting`, and `cot` (per [research.md](./research.md) decision 1), and `tags` — written with 3 tiered few-shot examples (simples/médio/complexo) matching the 3 complexity tiers actually present in `datasets/bug_to_user_story.jsonl`; verified via `utils.load_yaml` + `utils.validate_prompt_structure` → `(True, [])`

**Checkpoint**: `prompts/bug_to_user_story_v2.yml` exists and is structurally complete (content quality/scores are refined later in US3) — US2, US3, US4, US5 can now proceed

---

## Phase 3: User Story 1 - Retrieve the baseline prompt from the Hub (Priority: P1) — MVP

**Goal**: A single command reproduces the Hub's `leonanluppi/bug_to_user_story_v1` prompt locally as YAML

**Independent Test**: Run `python src/pull_prompts.py` with valid credentials and confirm `prompts/bug_to_user_story_v1.yml` matches what's published on the Hub

### Implementation for User Story 1

- [X] T005 [US1] Implement `pull_prompts_from_langsmith()` in `src/pull_prompts.py`: call `hub.pull("leonanluppi/bug_to_user_story_v1")`, convert the returned prompt to a plain dict (system prompt, user prompt, metadata), and write it via `utils.save_yaml` to `prompts/bug_to_user_story_v1.yml`, per [contracts/cli-commands.md](./contracts/cli-commands.md) — implemented with a `_extract_system_and_user_prompt()` helper that reads `.messages[].prompt.template` off the pulled `ChatPromptTemplate` (verified against a locally-built `ChatPromptTemplate.from_messages([...])` since there's no live Hub access in this environment), plus `Client().get_prompt(...)` to recover the repo's real `description`/`tags`/`created_at` metadata (not guessed) — `langchain.hub.pull` alone only returns the message template, not repo metadata
- [X] T006 [US1] Implement `main()` in `src/pull_prompts.py`: call `check_env_vars(["LANGSMITH_API_KEY"])`, call `print_section_header`, call the Step-T005 function inside a try/except that prints a clear actionable error and returns a non-zero exit code on failure (network error, missing credentials, prompt not found), and returns `0` with a confirmation message on success
- [X] T007 [US1] Run `python src/pull_prompts.py` twice (fresh pull, then re-pull) and confirm the acceptance scenarios in spec.md User Story 1 hold: the file is created/refreshed correctly both times with no manual cleanup needed — **done with real credentials**: ran against the real Hub, `prompts/bug_to_user_story_v1.yml` was refreshed with the real `leonanluppi/bug_to_user_story_v1` content (same duplicated-`{bug_report}` system/user prompt, real `created_at: 2025-11-19` from the Hub instead of the static placeholder date)

**Checkpoint**: User Story 1's code is complete and its failure path is verified; the success path (T007) needs real `LANGSMITH_API_KEY` credentials in `.env` to finish validating

---

## Phase 4: User Story 2 - Publish the optimized prompt as a public, versioned Hub artifact (Priority: P1)

**Goal**: `prompts/bug_to_user_story_v2.yml` can be validated and published to the Hub under the author's namespace, publicly, with technique metadata

**Independent Test**: Run `python src/push_prompts.py` against the Phase 2 draft and confirm the new version appears on the Hub dashboard, publicly accessible, with `techniques_applied` reflected in its metadata; then confirm a deliberately broken draft is rejected with no Hub call made

### Implementation for User Story 2

- [X] T008 [US2] Implement `validate_prompt(prompt_data)` in `src/push_prompts.py` as a thin wrapper around `utils.validate_prompt_structure(prompt_data)`, returning its `(is_valid, errors)` tuple unchanged (per [research.md](./research.md) decision 4 — no duplicated rules, Constitution Principle II) — verified directly: the real `v2.yml` passes `(True, [])`, and a deliberately broken dict (`[TODO]` + only 1 technique) is correctly rejected with `['system_prompt ainda contém TODOs', 'Mínimo de 2 técnicas requeridas, encontradas: 1']`
- [X] T009 [US2] Implement `push_prompt_to_langsmith(prompt_name, prompt_data)` in `src/push_prompts.py`: build a `ChatPromptTemplate.from_messages([("system", prompt_data["system_prompt"]), ("human", prompt_data["user_prompt"])])` and call `hub.push(prompt_name, chat_prompt_template, new_repo_is_public=True, new_repo_description=prompt_data["description"], tags=prompt_data.get("tags", []) + prompt_data["techniques_applied"])` (parameter name confirmed as `new_repo_description`, not `description`, by inspecting the installed `langchain.hub.push` signature), returning `True`/`False` and printing the resulting Hub URL on success — verified the template assembly locally: `input_variables == ['bug_report']` with no duplication, `messages` are `[SystemMessagePromptTemplate, HumanMessagePromptTemplate]` as expected; the actual `hub.push` network call itself is untested (needs real credentials)
- [X] T010 [US2] Implement `main()` in `src/push_prompts.py`: call `check_env_vars(["LANGSMITH_API_KEY", "USERNAME_LANGSMITH_HUB"])`, `load_yaml("prompts/bug_to_user_story_v2.yml")`, extract the `bug_to_user_story_v2` entry, call `validate_prompt` and abort (print every error, exit non-zero, no Hub call) if invalid, otherwise call `push_prompt_to_langsmith(f"{username}/bug_to_user_story_v2", ...)` and return `0`/non-zero accordingly (depends on T008, T009) — verified the missing-credentials path runs cleanly and exits `1` without attempting any Hub call
- [X] T011 [US2] Run `python src/push_prompts.py` and confirm on `https://smith.langchain.com/prompts` that `{USERNAME_LANGSMITH_HUB}/bug_to_user_story_v2` exists, is public, and shows the declared techniques as tags/description (depends on T010) — **done**: published to `igormoises/bug_to_user_story_v2` (required setting up the LangSmith Hub handle first, via the account's public-prompt visibility toggle). Verified via `Client().get_prompt(...)`: `is_public=True`, `description` matches, `tags=['bug-analysis', 'chain-of-thought', 'cot', 'few-shot', 'product-management', 'role-prompting', 'user-story', 'ChatPromptTemplate']`

**Checkpoint**: User Stories 1 AND 2 both fully done and verified against the real LangSmith Hub

---

## Phase 5: User Story 3 - Score the published prompt against the fixed dataset (Priority: P1)

**Goal**: The published `v2` prompt scores `>= 0.8` on all 5 metrics in the same `evaluate.py` run

**Independent Test**: Run `python src/evaluate.py` against a published prompt version and confirm a per-metric, per-example report plus an overall verdict that only reads "approved" when every metric clears 0.8

**Note**: `src/evaluate.py` and `src/metrics.py` are frozen (Constitution Principle II) — there is no code to write for this story. Its work is running the evaluation and iterating the *content* of `prompts/bug_to_user_story_v2.yml` (Phase 2/4) until the gate passes.

### Implementation for User Story 3

- [~] T012 [US3] Run `python src/evaluate.py` against the Phase 4 published version and record the reported Helpfulness, Correctness, F1-Score, Clarity, and Precision scores (depends on T011) — **blocked**: T011 (real Hub publish) hasn't happened yet, and `.env` still has no real `LANGSMITH_API_KEY` / `GOOGLE_API_KEY` (or `OPENAI_API_KEY`). Ran it once to confirm the expected failure: it correctly reports both missing variables and exits `1` before attempting any Hub/LLM call — no scores were produced or fabricated
- [ ] T013 [US3] If any metric scores below 0.8, revise `prompts/bug_to_user_story_v2.yml` (sharpen the persona, add/adjust few-shot examples, tighten the CoT reasoning steps, strengthen edge-case guidance), then repeat `python src/push_prompts.py` → `python src/evaluate.py` (expect 3-5 rounds total per spec Assumptions) until all 5 metrics pass (depends on T012; loops back to T010/T011)
- [ ] T014 [US3] Confirm and record the final `python src/evaluate.py` run reports "APROVADO" with all 5 metrics `>= 0.8` individually (not just on average), satisfying spec SC-001 (depends on T013)

**Checkpoint**: User Story 3 cannot proceed further without real credentials and a real Hub publish — this is the phase where actual LLM calls and real metric scores happen, so nothing here can be validated locally

---

## Phase 6: User Story 4 - Catch structural problems locally before publishing (Priority: P2)

**Goal**: `pytest tests/test_prompts.py` catches structural mistakes in `prompts/bug_to_user_story_v2.yml` without any network or LLM access

**Independent Test**: Run the suite against a deliberately broken draft (expect failures) and against the well-formed Phase 2/4 draft (expect all green)

### Implementation for User Story 4

- [X] T015 [US4] Implement `test_prompt_has_system_prompt` in `tests/test_prompts.py`: load `bug_to_user_story_v2` via the file's existing `load_prompts` helper and assert `system_prompt` is present and non-empty (per [contracts/cli-commands.md](./contracts/cli-commands.md))
- [X] T016 [US4] Implement `test_prompt_has_role_definition` in `tests/test_prompts.py`: assert `system_prompt` contains a persona-indicating phrase (e.g., "Você é um" / "Product Manager" / equivalent role marker)
- [X] T017 [US4] Implement `test_prompt_mentions_format` in `tests/test_prompts.py`: assert `system_prompt` references the required Markdown/User-Story output format
- [X] T018 [US4] Implement `test_prompt_has_few_shot_examples` in `tests/test_prompts.py`: assert `system_prompt` contains at least one worked input/output example (e.g., a recognizable example delimiter/keyword)
- [X] T019 [US4] Implement `test_prompt_no_todos` in `tests/test_prompts.py`: assert the literal substring `TODO` is absent from `system_prompt` (and `user_prompt`)
- [X] T020 [US4] Implement `test_minimum_techniques` in `tests/test_prompts.py`: assert `len(techniques_applied) >= 2` using `utils.validate_prompt_structure`'s result
- [X] T021 [US4] Run `pytest tests/test_prompts.py -v` and confirm all 6 tests pass with zero network calls (depends on T015-T020 and the Phase 2/4 `bug_to_user_story_v2.yml`) — all 6 passed in 0.03s; also verified the tests correctly FAIL against a deliberately broken prompt dict (missing persona/markdown/examples, with a `[TODO]` and only 1 technique), confirming the assertions discriminate real problems rather than being tautological

**Checkpoint**: All 4 P1/P2 user stories (US1, US2, US3, US4) have their code complete; US1/US2/US3's live-Hub steps remain blocked on real credentials, US4 is fully green and independently verified

---

## Phase 7: User Story 5 - Iterate and document the optimization journey (Priority: P3)

**Goal**: A reviewer can see, in the project's documentation, which techniques were applied, why, and how scores moved from `v1` to the final `v2`

**Independent Test**: After the Phase 5 iteration loop finishes, a reviewer reading `README.md` alone (no re-running the pipeline) can see the techniques, rationale, and before/after scores

### Implementation for User Story 5

- [X] T022 [US5] Write the `README.md` section "Técnicas Aplicadas (Fase 2)": which techniques were chosen (few-shot, role prompting, CoT — per [research.md](./research.md) decision 1), why each was chosen, and a concrete excerpt from `prompts/bug_to_user_story_v2.yml` showing each technique in use — written with a subsection per technique, each with "Por quê" + a real excerpt from the authored prompt
- [~] T023 [US5] Write the `README.md` section "Resultados Finais": the public LangSmith dashboard link, screenshots of the passing `evaluate.py` run (all 5 metrics `>= 0.8`), and a comparison table of `v1` vs final `v2` scores per metric (depends on T014 for final scores) — **blocked on T014**: wrote the section with an explicit "Pendente" notice (no fabricated numbers) plus a v1-vs-v2 comparison table with `_pendente_` placeholders, ready to fill in once a real `evaluate.py` run completes
- [X] T024 [US5] Write the `README.md` section "Como Executar": prerequisites, setup commands, and the exact command sequence for each phase (pull, edit, push, evaluate, test), matching [quickstart.md](./quickstart.md) — includes the Python 3.14/pydantic-core pitfall found in Phase 1
- [~] T025 [US5] In the LangSmith dashboard, confirm the evaluation dataset shows all 15 examples and detailed traces are visible for at least 3 of them; link or screenshot this in `README.md` (satisfies spec SC-006) — **blocked**: requires a real Hub account/dashboard, which needs the real credentials from T002

**Checkpoint**: All 5 user stories independently functional and documented

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Final sanity checks across the whole feature

- [~] T026 [P] Re-run `pytest tests/test_prompts.py -v` and `python src/evaluate.py` one final time end-to-end and confirm both are green (quickstart.md "Success signal") — `pytest` is green (6/6 passed). `evaluate.py` runs correctly end-to-end (dataset load, provider selection, error handling, final report format) but correctly reports `REPROVADO` with all metrics at `0.00`, since it can only reach the LangSmith API with the placeholder `FAKE_REPLACE_ME_...` credentials, which return `403 Forbidden` — **blocked on real credentials (T002/T011)** to get a real green run
- [X] T027 [P] Run `git status`/`git diff` on `prompts/bug_to_user_story_v1.yml`, `src/evaluate.py`, `src/metrics.py`, `src/utils.py`, and `datasets/bug_to_user_story.jsonl` and confirm none were modified, per Constitution Principle II — confirmed: `git diff --stat` on all 5 frozen files is empty; only `README.md`, `src/pull_prompts.py`, `src/push_prompts.py`, `tests/test_prompts.py` (expected edits) and the new `prompts/bug_to_user_story_v2.yml` show up in `git status`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup (needs `.env`/venv only if scripts are run, but the draft itself can be authored without them) — BLOCKS US2, US3, US4, US5 (not US1)
- **User Story 1 (Phase 3)**: Depends only on Setup — may run in parallel with Phase 2
- **User Story 2 (Phase 4)**: Depends on Foundational (Phase 2)
- **User Story 3 (Phase 5)**: Depends on User Story 2 (needs a published version to evaluate)
- **User Story 4 (Phase 6)**: Depends on Foundational (Phase 2) only — independent of US2/US3, can run any time after Phase 2
- **User Story 5 (Phase 7)**: Depends on User Story 3 (needs final scores) for T023/T025, and on Foundational for T022
- **Polish (Phase 8)**: Depends on all prior phases being complete

### User Story Dependencies

- **US1 (P1)**: No dependency on other stories — fully independent
- **US2 (P1)**: Depends on Foundational; independent of US1
- **US3 (P1)**: Depends on US2 (must have a published prompt to evaluate)
- **US4 (P2)**: Depends on Foundational only; independent of US2/US3 — can be done in parallel with them
- **US5 (P3)**: Depends on US3 for final results; otherwise independent

### Within Each User Story

- Tasks that touch the same file (`src/pull_prompts.py`, `src/push_prompts.py`, `tests/test_prompts.py`, `README.md`) are sequential by construction (no `[P]`) to avoid edit conflicts
- Implementation before the "run and confirm" validation task in each story
- Story complete before moving to the next priority, except US1/US4 which may run in parallel with other phases as noted above

### Parallel Opportunities

- T002 and T003 (Setup) can run in parallel — different concerns, no shared file
- Phase 3 (US1) can run in parallel with Phase 2 (Foundational) — no shared files
- Phase 6 (US4) can start as soon as Phase 2 is done, in parallel with Phases 4-5 (US2/US3) — different files (`tests/test_prompts.py` vs `src/push_prompts.py`)
- T026 and T027 (Polish) can run in parallel — independent verification checks, no file writes

---

## Parallel Example: Setup + Foundational + US1

```bash
# After T001 (venv) completes, these can run together:
Task: "Copy .env.example to .env and fill in credentials"
Task: "Read prompts/bug_to_user_story_v1.yml and datasets/bug_to_user_story.jsonl to note baseline weaknesses"

# Phase 2 (T004, drafting v2.yml) and Phase 3 (T005-T007, pull_prompts.py) touch
# entirely different files and can proceed at the same time once Setup is done.
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 3: User Story 1 (`pull_prompts.py`)
3. **STOP and VALIDATE**: `python src/pull_prompts.py` reproduces the baseline locally
4. This alone doesn't clear the challenge's pass bar, but proves the Hub connection and credential setup work before investing in prompt authoring

### Incremental Delivery (recommended path for this feature)

1. Setup (Phase 1) + Foundational (Phase 2) → draft `v2.yml` ready
2. US1 (Phase 3) → baseline reproducible locally (can overlap with step 1)
3. US2 (Phase 4) → optimized prompt publishable and rejecting invalid drafts
4. US4 (Phase 6) → fast local safety net in place (can overlap with step 3)
5. US3 (Phase 5) → the actual 3-5 round iteration loop until all 5 metrics `>= 0.8` (the challenge's real work)
6. US5 (Phase 7) → document the journey and results
7. Polish (Phase 8) → final end-to-end sanity check and frozen-file diff check

### Suggested Task Batching by Contributor

If more than one person is working this feature:

- Contributor A: US1 (`src/pull_prompts.py`) + US4 (`tests/test_prompts.py`) — independent of the Hub-publish path
- Contributor B: US2 (`src/push_prompts.py`) → US3 (iteration loop) → US5 (documentation) — the critical path to the pass gate

---

## Notes

- `[P]` tasks touch different files with no dependency on an incomplete task
- `[Story]` label maps each task to its user story for traceability
- The real bottleneck in this feature is prompt *content* quality (US3's iteration loop), not code volume — most files here are small and single-purpose
- Commit after each task or logical group
- Verify `pytest tests/test_prompts.py -v` stays green after every edit to `prompts/bug_to_user_story_v2.yml`
- Never edit `prompts/bug_to_user_story_v1.yml`, `src/evaluate.py`, `src/metrics.py`, `src/utils.py`, or `datasets/bug_to_user_story.jsonl` (Constitution Principle II)
