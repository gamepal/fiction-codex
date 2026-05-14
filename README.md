# fiction-codex

`fiction-codex` is a long-fiction rewrite pipeline for the `hiki-fiction-agent` PRD.

It proves the file contracts and orchestration for a three-stage long-fiction rewrite pipeline:

- Stage 1: ingest source text and create planning/satellite assets.
- Stage 2: run a 3-chapter pilot gate, generate deterministic chapter batches, run quality gates, deterministic WARN/FAIL revision routes, regression checks, satellite updates, and handoff files.
- Stage 3: validate completion and write `novel_final.txt`.

The default backend is deterministic, reproducible, and testable. A Kimi/OpenAI-compatible backend is also available for real provider runs.

## Install

```powershell
python -m pip install -e ".[dev]"
```

## Run

```powershell
fiction-codex run --task-dir out/demo --source source.txt --book-title 演示小说
```

## Kimi Backend

The default backend is `deterministic` and does not require network access.

To use Kimi API, set `MOONSHOT_API_KEY` and run:

```powershell
$env:MOONSHOT_API_KEY = "<your key>"
fiction-codex run --task-dir out/kimi-demo --source source.txt --book-title 演示小说 --backend kimi --llm-model kimi-k2.6 --llm-thinking disabled --max-completion-tokens 4096
```

Kimi uses the OpenAI-compatible endpoint `https://api.moonshot.cn/v1` and the model ID `kimi-k2.6`.

Real provider runs consume API credits and produce non-deterministic prose. API key values are read from environment variables and are not written to task artifacts.

For a generic OpenAI-compatible provider, use `--backend openai-compatible` with `--llm-base-url`, `--llm-api-key-env`, and `--llm-model`.

## Size Targets

Default generation targets:

- 60 chapters
- 1,100-2,500 characters per chapter
- 70,000-150,000 characters for `novel_final.txt`

The pipeline writes per-chapter `target_chars`, adjusts remaining chapter budgets after each batch, fails chapters below the minimum, revises chapters above the maximum, and blocks final assembly if the final manuscript falls outside the configured range.

The output includes:

- `research/source.original.txt`
- `research/source.cleaned.txt`
- `research/source_index.json`
- `documents/*`
- `state/pipeline_state.json`
- `state/completed_chapters.json`
- `state/batch_state.json`
- `tracking/rhythm_log.json`
- `tracking/handoff_batch_001.md`
- `logs/events.jsonl`
- `logs/agent_calls.jsonl`
- `quality/*`
- `chapters/chapter_001.txt` through `chapter_060.txt`
- `novel_final.txt`

## Validate

```powershell
fiction-codex validate --task-dir out/demo
```

## Assemble

```powershell
fiction-codex assemble --task-dir out/demo
```
