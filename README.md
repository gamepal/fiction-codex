# fiction-codex

`fiction-codex` is a deterministic MVP pipeline for the `hiki-fiction-agent` PRD.

It proves the file contracts and orchestration for a three-stage long-fiction rewrite pipeline:

- Stage 1: ingest source text and create planning/satellite assets.
- Stage 2: generate deterministic chapter batches, run quality gates, regression checks, satellite updates, and handoff files.
- Stage 3: validate completion and write `novel_final.txt`.

The MVP does not call a real LLM and does not attempt to produce publish-quality prose. It uses `DeterministicAgentBackend` so the pipeline is reproducible and testable.

## Install

```powershell
python -m pip install -e ".[dev]"
```

## Run

```powershell
fiction-codex run --task-dir out/demo --source source.txt --book-title 演示小说
```

The output includes:

- `research/source.original.txt`
- `research/source.cleaned.txt`
- `research/source_index.json`
- `documents/*`
- `state/completed_chapters.json`
- `tracking/rhythm_log.json`
- `tracking/handoff_batch_001.md`
- `quality/*`
- `chapters/chapter_001.txt` through `chapter_060.txt`
- `novel_final.txt`

## Validate

```powershell
fiction-codex validate --task-dir out/demo
```

## Assemble

```powershell
fiction-codex assemble --task-dir out/demo --source source.txt --book-title 演示小说
```
