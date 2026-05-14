# fiction-codex MVP Pipeline Design

## Context

The repository currently has a previous Python CLI implementation in Git history, while the working tree contains a new PRD and reference artifacts. The MVP will use the historical Python package shape as the base, restore the deleted source and tests, and extend them toward the PRD without modifying the current untracked PRD/reference files.

## Goal

Build a runnable and testable `fiction-codex` CLI that turns a source novel text into a complete task directory with Stage 1 assets, Stage 2 batch chapter artifacts, quality reports, satellite-file updates, and a Stage 3 `novel_final.txt`.

The MVP proves the orchestration, file contracts, status transitions, and validation gates. It does not attempt to generate publish-quality prose.

## Non-Goals

- No real LLM provider integration in this phase.
- No web UI.
- No DOCX or Markdown export as a required deliverable.
- No subjective 90+ literary scoring beyond structured quality-report placeholders and deterministic rule checks.
- No attempt to rewrite the reference novel content automatically.

## Recommended Approach

Use the existing Python package from Git history as the foundation:

- Restore `pyproject.toml`, `README.md`, `src/fiction_codex/**`, and `tests/**`.
- Keep the package as a CLI-first Python project.
- Replace the current single-task happy path with a PRD-aligned three-stage pipeline.
- Add deterministic `AgentBackend` interfaces so the same pipeline can later call real LLMs.

This minimizes rebuild cost and preserves existing tests while letting the MVP become PRD-compatible.

## Architecture

### CLI Layer

The CLI exposes:

```text
fiction-codex run --task-dir <dir> --source <source.txt> --book-title <title>
fiction-codex validate --task-dir <dir>
fiction-codex assemble --task-dir <dir>
```

`run` executes Stage 1, Stage 2, then Stage 3. `validate` reruns deterministic checks against an existing task directory. `assemble` only performs final assembly after validating completion state.

### Orchestration Layer

`PipelineOrchestrator` coordinates the stages:

1. Load `TaskConfig`.
2. Create task directory layout.
3. Run Stage 1.
4. Run Pilot Gate for the first 3 chapters.
5. Run Stage 2 batches until all 60 chapters are archived.
6. Run Stage 3 validation and assembly.
7. Persist every stage event to an append-only JSONL log.

The orchestrator is responsible for state transitions. Workers produce outputs and reports, but do not silently advance chapter or batch state.

### Agent Backend Layer

The MVP defines an interface:

```python
class AgentBackend(Protocol):
    def complete(self, request: AgentRequest) -> AgentResult: ...
```

The default implementation is `DeterministicAgentBackend`. It creates predictable markdown/text/json artifacts from templates and input metadata. This keeps tests stable and makes all pipeline behavior reproducible.

Later LLM integrations can implement the same interface without changing the orchestration code.

### Worker Layer

Workers are small modules with focused responsibilities:

- `ingest`: read source text, normalize line endings, preserve original file, create chapter index.
- `stage1_assets`: generate requirement analysis, structure design, satellite files, and 4 volume outlines.
- `outline`: validate 60 planned chapters and required `Deps`.
- `writer`: generate deterministic chapter text for a batch.
- `quality_gate`: run mechanical checks and combine style/continuity placeholder reports into PASS/WARN/FAIL.
- `revision`: route WARN/FAIL to deterministic repair or rewrite attempts with retry limits.
- `regression`: run L1/L2/L3 checks.
- `satellite`: update and review satellite files.
- `handoff`: generate bounded batch handoff files.
- `assembly`: validate and write `novel_final.txt`.

## Task Directory Contract

Each run creates this layout:

```text
<task_dir>/
  config.json
  state/
    pipeline_state.json
    completed_chapters.json
    batch_state.json
  research/
    source.original.txt
    source.cleaned.txt
    source_index.json
  documents/
    requirement_analysis.md
    structure_design.md
    world_bible.md
    char_profiles.md
    foreshadowing_registry.json
    plot_threads.md
    chapter_summaries.md
    outline_vol_1.md
    outline_vol_2.md
    outline_vol_3.md
    outline_vol_4.md
  tracking/
    foreshadowing_deps.json
    rhythm_log.json
    handoff_batch_001.md
  chapters/
    chapter_001.txt
  quality/
    quality_report_batch_001.json
    regression_batch_001.json
    satellite_review_batch_001.json
  logs/
    events.jsonl
    agent_calls.jsonl
  novel_final.txt
```

The MVP may keep compatibility helpers for old filenames during migration, but PRD-style filenames are the canonical outputs.

## Data Model

### TaskConfig

Fields:

- `book_title`
- `chapter_target`, default `60`
- `target_min_chars`, default `70000`
- `target_max_chars`, default `150000`
- `batch_size`, default `2`
- `climax_batch_size`, default `1`
- `pilot_chapters`, default `3`
- `stage1_max_retries`, default `3`
- `stage2_max_rewrites`, default `3`
- `quality_target`, default `90`
- `manual_review_frequency`, default `10`

### ChapterStatus

The MVP uses PRD statuses exactly:

- `PLANNED`
- `DRAFTING`
- `REVIEWING`
- `REVISING`
- `PASSED`
- `ARCHIVED`
- `NEEDS_HUMAN_REVIEW`
- `BLOCKED`

### BatchStatus

The MVP uses PRD batch statuses exactly:

- `READY`
- `RUNNING`
- `WARN_REVISION`
- `FAIL_REWRITE`
- `REGRESSION_TESTING`
- `ARCHIVED`
- `NEEDS_HUMAN_REVIEW`
- `BLOCKED`

### ReviewStatus

Quality gates return:

- `PASS`
- `WARN`
- `FAIL`

## Stage 1 Behavior

Stage 1 performs:

1. Preserve the original source at `research/source.original.txt`.
2. Normalize text into `research/source.cleaned.txt`.
3. Detect source chapter headings and write `research/source_index.json`.
4. Generate deterministic Stage 1 documents.
5. Generate 4 volume outlines with 15 chapters each.
6. Ensure all 60 planned chapters include `Deps`.
7. Initialize `completed_chapters.json`, `foreshadowing_deps.json`, and `rhythm_log.json`.

The deterministic assets are simple but structurally valid. They must contain enough data for Stage 2 and regression checks.

## Pilot Gate

Before full Stage 2, the orchestrator writes and reviews chapters 1-3.

- PASS unlocks full writing.
- FAIL increments a Stage 1 retry counter.
- After 3 failed attempts, the best available pilot is marked `NEEDS_HUMAN_REVIEW` and the MVP continues.

The deterministic backend should normally PASS the pilot so the happy path is fast. Tests will also cover a forced-failure backend.

## Stage 2 Behavior

Stage 2 loops over chapter batches:

1. Create or load `BatchState`.
2. Load current satellite files and previous handoff.
3. Generate chapter text through `AgentBackend`.
4. Run mechanical quality checks:
   - UTF-8 readable.
   - chapter file exists.
   - no unapproved English leakage.
   - AI banned phrase count under threshold.
   - em dash density under threshold.
5. Create style and continuity reports from deterministic reviewers.
6. Combine reports into PASS/WARN/FAIL.
7. WARN triggers deterministic style/continuity revision.
8. FAIL triggers deterministic rewrite attempts up to 3.
9. After review, run L1/L2/L3 regression.
10. Update satellite files.
11. Generate handoff under the configured token cap.
12. Archive chapters and update state.

Best-of-N fallback in the MVP is represented by choosing the highest-scoring deterministic attempt and marking affected chapters `NEEDS_HUMAN_REVIEW`.

## Stage 3 Behavior

Stage 3 only runs when all 60 chapters are `ARCHIVED` or `NEEDS_HUMAN_REVIEW`.

Validation checks:

- Exactly 60 chapter files exist.
- Chapter numbers are contiguous.
- Each chapter is UTF-8 readable.
- `completed_chapters.json` matches file presence.
- No foreshadowing entry remains `DANGLING`.
- `rhythm_log.json` contains 60 chapter entries.

The MVP writes `novel_final.txt` by concatenating chapters with a stable chapter separator:

```text

===== Chapter 001 =====

```

If final character count is outside 70,000-150,000, the MVP records a WARN instead of BLOCKED because deterministic stub chapters will be short. The implementation must make this explicit in `final_validation.json` so the limitation is visible.

## Error Handling

- Missing source file: fail fast with a CLI error and no task state mutation after directory creation.
- Invalid config: fail before Stage 1 begins.
- Missing required satellite file during Stage 2: mark current batch `BLOCKED`.
- Quality FAIL beyond retry limit: mark chapters `NEEDS_HUMAN_REVIEW` and continue.
- Regression failure: mark current batch `BLOCKED`; do not archive.
- Assembly before completion: fail with a validation error.

Every failure writes an event to `logs/events.jsonl`.

## Testing Strategy

Tests are written first for each behavior.

Required coverage:

- CLI help and command smoke tests.
- Source ingestion preserves original text and creates an index.
- Stage 1 creates all canonical assets and exactly 60 planned chapters.
- State models accept PRD statuses and reject unknown values.
- Pilot Gate passes on default backend and retries on forced-failure backend.
- Stage 2 batch happy path archives chapters and updates satellite files.
- Quality gate catches English leakage, banned phrases, em dash density, and missing files.
- WARN route creates a revision report.
- FAIL route respects retry limit and marks `NEEDS_HUMAN_REVIEW`.
- L1/L2/L3 regression reports are persisted.
- Stage 3 refuses incomplete projects.
- Stage 3 writes `novel_final.txt` for a complete 60-chapter task.
- Full pipeline integration test runs with a tiny source file and deterministic stub backend.

## Migration Notes

The old implementation has useful modules but does not match the PRD closely enough:

- Old batch size was 3; MVP default becomes 2.
- Old final output was Markdown and DOCX; MVP required output becomes `novel_final.txt`.
- Old statuses were lowercase and incomplete; MVP uses PRD uppercase statuses.
- Old reviewers were mostly placeholders; MVP keeps placeholders but adds deterministic rule checks and report contracts.

Restoration should be done by reintroducing files from Git history, then modifying them through TDD.

## Acceptance Criteria

The MVP is complete when:

- `pytest` passes.
- `fiction-codex run` completes on a small sample source.
- The run creates all canonical directories and required files.
- `state/completed_chapters.json` tracks 60 chapters.
- At least one quality report, regression report, satellite review, rhythm log, and handoff file are generated.
- `novel_final.txt` exists and contains 60 chapter separators.
- The README documents the MVP scope, commands, and known deterministic-stub limitation.
