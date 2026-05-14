# Fiction Codex MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore the Python CLI project and implement the PRD-aligned deterministic MVP pipeline that produces Stage 1 assets, Stage 2 batch artifacts, quality reports, satellite updates, and `novel_final.txt`.

**Architecture:** Restore the historical `fiction_codex` Python package, then evolve it into a three-stage orchestrator. Keep LLM work behind an `AgentBackend` protocol with a deterministic implementation for testable MVP behavior.

**Tech Stack:** Python 3.12, Typer, Pydantic, pytest, pathlib/json standard library.

---

## File Structure

Restore from Git history:

- `README.md`: user-facing MVP commands and limitations.
- `pyproject.toml`: Python package metadata and test configuration.
- `src/fiction_codex/__init__.py`: package marker.
- `src/fiction_codex/cli.py`: Typer commands.
- `src/fiction_codex/orchestrator.py`: three-stage pipeline coordinator.
- `src/fiction_codex/paths.py`: task directory contract.
- `src/fiction_codex/io/files.py`: UTF-8 JSON/text helpers.
- `src/fiction_codex/models/pipeline.py`: config, stage/status, state models.
- `src/fiction_codex/models/reviews.py`: quality and regression report models.
- `src/fiction_codex/workers/*`: focused pipeline workers.
- `tests/**`: replace old tests with PRD-aligned TDD tests.

Create new files:

- `src/fiction_codex/agents.py`: `AgentBackend`, request/result models, deterministic backend.
- `src/fiction_codex/workers/stage1_assets.py`: deterministic Stage 1 asset generation.
- `src/fiction_codex/workers/quality_gate.py`: mechanical checks and report combiner.
- `src/fiction_codex/workers/regression.py`: L1/L2/L3 deterministic checks.
- `src/fiction_codex/workers/satellite.py`: satellite file update and review.
- `src/fiction_codex/workers/handoff.py`: bounded handoff writer.
- `src/fiction_codex/workers/assembly.py`: final validation and `novel_final.txt`.
- `tests/workers/test_stage1_assets.py`
- `tests/workers/test_quality_gate.py`
- `tests/workers/test_regression_satellite.py`
- `tests/workers/test_stage2_batch.py`
- `tests/workers/test_assembly.py`

Remove or stop using old files whose behavior conflicts with the MVP:

- `src/fiction_codex/workers/exporter.py`: DOCX export is not part of MVP.
- `src/fiction_codex/workers/extractor.py`: replaced by deterministic Stage 1 generation.
- `src/fiction_codex/workers/planner.py`: replaced by `stage1_assets.py`.
- `src/fiction_codex/workers/review_mechanical.py`, `review_style.py`, `review_continuity.py`: replaced by `quality_gate.py` and deterministic reports.
- `src/fiction_codex/workers/assembler.py`: replaced by `assembly.py`.

---

### Task 1: Restore Historical Python Baseline

**Files:**
- Restore: `README.md`
- Restore: `pyproject.toml`
- Restore: `src/fiction_codex/**`
- Restore: `tests/**`

- [ ] **Step 1: Restore deleted tracked files from HEAD**

Run:

```powershell
git restore -- README.md pyproject.toml src tests
```

Expected: `git status --short` no longer lists deleted `README.md`, `pyproject.toml`, `src/**`, or `tests/**`.

- [ ] **Step 2: Run the historical test suite**

Run:

```powershell
python -m pytest
```

Expected: existing tests pass before MVP changes begin. If dependencies are missing, install the package in editable mode:

```powershell
python -m pip install -e ".[dev]"
python -m pytest
```

- [ ] **Step 3: Commit restored baseline**

Run:

```powershell
git add README.md pyproject.toml src tests
git commit -m "chore: restore python pipeline baseline"
```

Expected: commit succeeds without staging `PRD.md` or `docs/references/**`.

---

### Task 2: Define MVP Models and Path Contract

**Files:**
- Modify: `src/fiction_codex/models/pipeline.py`
- Modify: `src/fiction_codex/models/reviews.py`
- Modify: `src/fiction_codex/paths.py`
- Modify: `src/fiction_codex/io/files.py`
- Test: `tests/models/test_pipeline_models.py`
- Test: `tests/io/test_paths.py`

- [ ] **Step 1: Write failing model tests**

Replace `tests/models/test_pipeline_models.py` with:

```python
import pytest
from pydantic import ValidationError

from fiction_codex.models.pipeline import (
    BatchStatus,
    ChapterStatus,
    PipelineStage,
    TaskConfig,
)
from fiction_codex.models.reviews import ReviewStatus


def test_task_config_defaults_match_prd() -> None:
    config = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
    )

    assert config.chapter_target == 60
    assert config.target_min_chars == 70_000
    assert config.target_max_chars == 150_000
    assert config.batch_size == 2
    assert config.climax_batch_size == 1
    assert config.pilot_chapters == 3
    assert config.stage1_max_retries == 3
    assert config.stage2_max_rewrites == 3
    assert config.quality_target == 90
    assert config.manual_review_frequency == 10


def test_task_config_rejects_invalid_batch_size() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            batch_size=0,
        )


def test_pipeline_statuses_use_prd_values() -> None:
    assert ChapterStatus.PLANNED.value == "PLANNED"
    assert ChapterStatus.DRAFTING.value == "DRAFTING"
    assert ChapterStatus.REVIEWING.value == "REVIEWING"
    assert ChapterStatus.REVISING.value == "REVISING"
    assert ChapterStatus.PASSED.value == "PASSED"
    assert ChapterStatus.ARCHIVED.value == "ARCHIVED"
    assert ChapterStatus.NEEDS_HUMAN_REVIEW.value == "NEEDS_HUMAN_REVIEW"
    assert ChapterStatus.BLOCKED.value == "BLOCKED"

    assert BatchStatus.READY.value == "READY"
    assert BatchStatus.RUNNING.value == "RUNNING"
    assert BatchStatus.WARN_REVISION.value == "WARN_REVISION"
    assert BatchStatus.FAIL_REWRITE.value == "FAIL_REWRITE"
    assert BatchStatus.REGRESSION_TESTING.value == "REGRESSION_TESTING"
    assert BatchStatus.ARCHIVED.value == "ARCHIVED"
    assert BatchStatus.NEEDS_HUMAN_REVIEW.value == "NEEDS_HUMAN_REVIEW"
    assert BatchStatus.BLOCKED.value == "BLOCKED"

    assert PipelineStage.STAGE_1.value == "STAGE_1"
    assert PipelineStage.PILOT_GATE.value == "PILOT_GATE"
    assert PipelineStage.STAGE_2.value == "STAGE_2"
    assert PipelineStage.STAGE_3.value == "STAGE_3"
    assert PipelineStage.COMPLETED.value == "COMPLETED"
    assert PipelineStage.FAILED.value == "FAILED"

    assert ReviewStatus.PASS.value == "PASS"
    assert ReviewStatus.WARN.value == "WARN"
    assert ReviewStatus.FAIL.value == "FAIL"
```

- [ ] **Step 2: Write failing path tests**

Replace `tests/io/test_paths.py` with:

```python
from pathlib import Path

from fiction_codex.paths import TaskPaths


def test_task_paths_create_prd_directories(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    assert paths.root.exists()
    assert paths.state_dir.exists()
    assert paths.research_dir.exists()
    assert paths.documents_dir.exists()
    assert paths.tracking_dir.exists()
    assert paths.chapters_dir.exists()
    assert paths.quality_dir.exists()
    assert paths.logs_dir.exists()


def test_task_paths_expose_canonical_files(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")

    assert paths.config_path == tmp_path / "task" / "config.json"
    assert paths.pipeline_state_path == tmp_path / "task" / "state" / "pipeline_state.json"
    assert paths.completed_chapters_path == tmp_path / "task" / "state" / "completed_chapters.json"
    assert paths.batch_state_path == tmp_path / "task" / "state" / "batch_state.json"
    assert paths.original_source_path == tmp_path / "task" / "research" / "source.original.txt"
    assert paths.cleaned_source_path == tmp_path / "task" / "research" / "source.cleaned.txt"
    assert paths.source_index_path == tmp_path / "task" / "research" / "source_index.json"
    assert paths.final_text_path == tmp_path / "task" / "novel_final.txt"
    assert paths.chapter_path(1).name == "chapter_001.txt"
    assert paths.handoff_path(1).name == "handoff_batch_001.md"
```

- [ ] **Step 3: Verify tests fail**

Run:

```powershell
python -m pytest tests/models/test_pipeline_models.py tests/io/test_paths.py -q
```

Expected: failures mention missing enum values, missing config fields, or missing `TaskPaths` properties.

- [ ] **Step 4: Implement models**

Replace `src/fiction_codex/models/pipeline.py` with:

```python
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class PipelineStage(str, Enum):
    STAGE_1 = "STAGE_1"
    PILOT_GATE = "PILOT_GATE"
    STAGE_2 = "STAGE_2"
    STAGE_3 = "STAGE_3"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ChapterStatus(str, Enum):
    PLANNED = "PLANNED"
    DRAFTING = "DRAFTING"
    REVIEWING = "REVIEWING"
    REVISING = "REVISING"
    PASSED = "PASSED"
    ARCHIVED = "ARCHIVED"
    NEEDS_HUMAN_REVIEW = "NEEDS_HUMAN_REVIEW"
    BLOCKED = "BLOCKED"


class BatchStatus(str, Enum):
    READY = "READY"
    RUNNING = "RUNNING"
    WARN_REVISION = "WARN_REVISION"
    FAIL_REWRITE = "FAIL_REWRITE"
    REGRESSION_TESTING = "REGRESSION_TESTING"
    ARCHIVED = "ARCHIVED"
    NEEDS_HUMAN_REVIEW = "NEEDS_HUMAN_REVIEW"
    BLOCKED = "BLOCKED"


class TaskConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_dir: str
    source_txt: str
    book_title: str
    chapter_target: int = Field(default=60, ge=1)
    target_min_chars: int = Field(default=70_000, ge=1)
    target_max_chars: int = Field(default=150_000, ge=1)
    batch_size: int = Field(default=2, ge=1)
    climax_batch_size: int = Field(default=1, ge=1)
    pilot_chapters: int = Field(default=3, ge=1)
    stage1_max_retries: int = Field(default=3, ge=0)
    stage2_max_rewrites: int = Field(default=3, ge=0)
    quality_target: int = Field(default=90, ge=0, le=100)
    manual_review_frequency: int = Field(default=10, ge=1)


class ChapterRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chapter: int = Field(ge=1)
    title: str
    status: ChapterStatus
    deps: list[int] = Field(default_factory=list)
    char_count: int = 0
    needs_human_review: bool = False


class BatchRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_id: int = Field(ge=1)
    chapters: list[int]
    status: BatchStatus
    attempts: int = 0
```

Replace `src/fiction_codex/models/reviews.py` with:

```python
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ReviewStatus(str, Enum):
    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    chapter: str | None = None
    severity: str = "warning"


class ReviewReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    batch_label: str
    status: ReviewStatus
    score: int = Field(default=100, ge=0, le=100)
    issues: list[ReviewIssue] = Field(default_factory=list)


class RegressionReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_label: str
    status: ReviewStatus
    l1_passed: bool
    l2_passed: bool
    l3_passed: bool
    issues: list[ReviewIssue] = Field(default_factory=list)
```

- [ ] **Step 5: Implement path contract and IO helpers**

Replace `src/fiction_codex/paths.py` with:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class TaskPaths:
    root: Path
    state_dir: Path
    documents_dir: Path
    research_dir: Path
    tracking_dir: Path
    chapters_dir: Path
    quality_dir: Path
    logs_dir: Path

    @classmethod
    def from_root(cls, root: Path) -> "TaskPaths":
        return cls(
            root=root,
            state_dir=root / "state",
            documents_dir=root / "documents",
            research_dir=root / "research",
            tracking_dir=root / "tracking",
            chapters_dir=root / "chapters",
            quality_dir=root / "quality",
            logs_dir=root / "logs",
        )

    def ensure_dirs(self) -> None:
        for path in (
            self.root,
            self.state_dir,
            self.documents_dir,
            self.research_dir,
            self.tracking_dir,
            self.chapters_dir,
            self.quality_dir,
            self.logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    @property
    def config_path(self) -> Path:
        return self.root / "config.json"

    @property
    def pipeline_state_path(self) -> Path:
        return self.state_dir / "pipeline_state.json"

    @property
    def completed_chapters_path(self) -> Path:
        return self.state_dir / "completed_chapters.json"

    @property
    def batch_state_path(self) -> Path:
        return self.state_dir / "batch_state.json"

    @property
    def original_source_path(self) -> Path:
        return self.research_dir / "source.original.txt"

    @property
    def cleaned_source_path(self) -> Path:
        return self.research_dir / "source.cleaned.txt"

    @property
    def source_index_path(self) -> Path:
        return self.research_dir / "source_index.json"

    @property
    def rhythm_log_path(self) -> Path:
        return self.tracking_dir / "rhythm_log.json"

    @property
    def foreshadowing_deps_path(self) -> Path:
        return self.tracking_dir / "foreshadowing_deps.json"

    @property
    def final_text_path(self) -> Path:
        return self.root / "novel_final.txt"

    def chapter_path(self, chapter: int) -> Path:
        return self.chapters_dir / f"chapter_{chapter:03d}.txt"

    def handoff_path(self, batch_id: int) -> Path:
        return self.tracking_dir / f"handoff_batch_{batch_id:03d}.md"
```

Replace `src/fiction_codex/io/files.py` with:

```python
import json
from pathlib import Path
from typing import Any


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
```

- [ ] **Step 6: Verify model and path tests pass**

Run:

```powershell
python -m pytest tests/models/test_pipeline_models.py tests/io/test_paths.py -q
```

Expected: all tests pass.

- [ ] **Step 7: Commit**

Run:

```powershell
git add src/fiction_codex/models/pipeline.py src/fiction_codex/models/reviews.py src/fiction_codex/paths.py src/fiction_codex/io/files.py tests/models/test_pipeline_models.py tests/io/test_paths.py
git commit -m "feat: add prd pipeline models and paths"
```

---

### Task 3: Implement Source Ingestion and Stage 1 Assets

**Files:**
- Modify: `src/fiction_codex/workers/ingestor.py`
- Create: `src/fiction_codex/workers/stage1_assets.py`
- Test: `tests/workers/test_ingestor.py`
- Test: `tests/workers/test_stage1_assets.py`

- [ ] **Step 1: Write failing ingestion tests**

Replace `tests/workers/test_ingestor.py` with:

```python
from pathlib import Path

from fiction_codex.io.files import read_json
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.ingestor import ingest_txt


def test_ingest_preserves_original_and_creates_index(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\r\n正文A\r\n\r\n第二章 夜雨\r\n正文B", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    result = ingest_txt(source_txt=source, task_paths=paths)

    assert paths.original_source_path.read_text(encoding="utf-8") == source.read_text(encoding="utf-8")
    assert paths.cleaned_source_path.read_text(encoding="utf-8") == "第一章 起风了\n正文A\n第二章 夜雨\n正文B"
    index = read_json(paths.source_index_path)
    assert index["source_name"] == "source.txt"
    assert index["chapter_count"] == 2
    assert index["chapters"][0]["number"] == 1
    assert index["chapters"][0]["title"] == "第一章 起风了"
    assert result.chapter_count == 2
```

- [ ] **Step 2: Write failing Stage 1 tests**

Create `tests/workers/test_stage1_assets.py`:

```python
from pathlib import Path

from fiction_codex.io.files import read_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.ingestor import ingest_txt
from fiction_codex.workers.stage1_assets import build_stage1_assets


def test_stage1_creates_canonical_documents_and_60_planned_chapters(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt=str(source), book_title="演示小说")
    ingest_txt(source_txt=source, task_paths=paths)

    build_stage1_assets(config=config, task_paths=paths)

    required_docs = [
        "requirement_analysis.md",
        "structure_design.md",
        "world_bible.md",
        "char_profiles.md",
        "foreshadowing_registry.json",
        "plot_threads.md",
        "chapter_summaries.md",
        "outline_vol_1.md",
        "outline_vol_2.md",
        "outline_vol_3.md",
        "outline_vol_4.md",
    ]
    for name in required_docs:
        assert (paths.documents_dir / name).exists()

    completed = read_json(paths.completed_chapters_path)
    assert len(completed["chapters"]) == 60
    assert completed["chapters"][0]["status"] == ChapterStatus.PLANNED.value
    assert completed["chapters"][0]["deps"] == []
    assert completed["chapters"][1]["deps"] == [1]

    assert read_json(paths.foreshadowing_deps_path)["foreshadowing"] == []
    assert read_json(paths.rhythm_log_path)["chapters"] == []
```

- [ ] **Step 3: Verify tests fail**

Run:

```powershell
python -m pytest tests/workers/test_ingestor.py tests/workers/test_stage1_assets.py -q
```

Expected: failures for missing original-source preservation and missing `stage1_assets.py`.

- [ ] **Step 4: Implement ingestion**

Replace `src/fiction_codex/workers/ingestor.py` with:

```python
import re
from pathlib import Path

from pydantic import BaseModel

from fiction_codex.io.files import write_json, write_text
from fiction_codex.paths import TaskPaths


class IngestResult(BaseModel):
    cleaned_path: str
    index_path: str
    chapter_count: int
    total_chars: int


def _split_chapters(text: str) -> list[dict[str, object]]:
    pattern = r"(第[一二三四五六七八九十百千万0-9]+章[^\n]*)"
    parts = re.split(pattern, text)
    chapters: list[dict[str, object]] = []
    for index in range(1, len(parts), 2):
        title = parts[index].strip()
        body = parts[index + 1].strip() if index + 1 < len(parts) else ""
        chapters.append({"number": len(chapters) + 1, "title": title, "body": body, "char_count": len(body)})
    return chapters


def ingest_txt(source_txt: Path, task_paths: TaskPaths) -> IngestResult:
    raw = source_txt.read_text(encoding="utf-8")
    write_text(task_paths.original_source_path, raw)

    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = "\n".join(line.rstrip() for line in normalized.splitlines() if line.strip())
    chapters = _split_chapters(cleaned)

    write_text(task_paths.cleaned_source_path, cleaned)
    write_json(
        task_paths.source_index_path,
        {
            "source_name": source_txt.name,
            "chapter_count": len(chapters),
            "total_chars": len(cleaned),
            "chapters": chapters,
        },
    )
    return IngestResult(
        cleaned_path=str(task_paths.cleaned_source_path),
        index_path=str(task_paths.source_index_path),
        chapter_count=len(chapters),
        total_chars=len(cleaned),
    )
```

- [ ] **Step 5: Implement Stage 1 assets**

Create `src/fiction_codex/workers/stage1_assets.py`:

```python
from fiction_codex.io.files import read_json, write_json, write_text
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


def _chapter_title(chapter: int) -> str:
    return f"第{chapter:03d}章"


def build_stage1_assets(config: TaskConfig, task_paths: TaskPaths) -> None:
    source_index = read_json(task_paths.source_index_path)
    book_title = config.book_title

    write_text(
        task_paths.documents_dir / "requirement_analysis.md",
        f"# {book_title} Requirement Analysis\n\nSource chapters: {source_index['chapter_count']}\n",
    )
    write_text(
        task_paths.documents_dir / "structure_design.md",
        f"# {book_title} Structure Design\n\nTarget chapters: {config.chapter_target}\n",
    )
    write_text(task_paths.documents_dir / "world_bible.md", f"# {book_title} World Bible\n")
    write_text(task_paths.documents_dir / "char_profiles.md", f"# {book_title} Character Profiles\n")
    write_json(task_paths.documents_dir / "foreshadowing_registry.json", {"items": []})
    write_text(task_paths.documents_dir / "plot_threads.md", f"# {book_title} Plot Threads\n")
    write_text(task_paths.documents_dir / "chapter_summaries.md", f"# {book_title} Chapter Summaries\n")

    chapters = []
    for chapter in range(1, config.chapter_target + 1):
        deps = [] if chapter == 1 else [chapter - 1]
        chapters.append(
            {
                "chapter": chapter,
                "title": _chapter_title(chapter),
                "status": ChapterStatus.PLANNED.value,
                "deps": deps,
                "char_count": 0,
                "needs_human_review": False,
            }
        )

    for volume in range(1, 5):
        start = (volume - 1) * 15 + 1
        end = volume * 15
        lines = [f"# Outline Vol {volume}\n"]
        for chapter in range(start, end + 1):
            deps = "none" if chapter == 1 else f"Ch {chapter - 1:03d}"
            lines.append(f"## Ch {chapter:03d}: {_chapter_title(chapter)}\n- Deps: {deps}\n")
        write_text(task_paths.documents_dir / f"outline_vol_{volume}.md", "\n".join(lines))

    write_json(task_paths.completed_chapters_path, {"chapters": chapters})
    write_json(task_paths.batch_state_path, {"batches": []})
    write_json(task_paths.foreshadowing_deps_path, {"foreshadowing": []})
    write_json(task_paths.rhythm_log_path, {"chapters": []})
```

- [ ] **Step 6: Verify Stage 1 tests pass**

Run:

```powershell
python -m pytest tests/workers/test_ingestor.py tests/workers/test_stage1_assets.py -q
```

Expected: all tests pass.

- [ ] **Step 7: Commit**

Run:

```powershell
git add src/fiction_codex/workers/ingestor.py src/fiction_codex/workers/stage1_assets.py tests/workers/test_ingestor.py tests/workers/test_stage1_assets.py
git commit -m "feat: build stage one assets"
```

---

### Task 4: Add Agent Backend and Deterministic Writer

**Files:**
- Create: `src/fiction_codex/agents.py`
- Modify: `src/fiction_codex/workers/writer.py`
- Test: `tests/workers/test_writer.py`

- [ ] **Step 1: Write failing writer tests**

Replace `tests/workers/test_writer.py` with:

```python
from pathlib import Path

from fiction_codex.agents import DeterministicAgentBackend
from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.writer import write_batch


def test_write_batch_creates_prd_text_chapters_and_updates_state(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter": chapter,
                    "title": f"第{chapter:03d}章",
                    "status": ChapterStatus.PLANNED.value,
                    "deps": [] if chapter == 1 else [chapter - 1],
                    "char_count": 0,
                    "needs_human_review": False,
                }
                for chapter in range(1, 61)
            ]
        },
    )

    write_batch(
        config=config,
        task_paths=paths,
        chapter_numbers=[1, 2],
        backend=DeterministicAgentBackend(),
    )

    assert paths.chapter_path(1).exists()
    assert paths.chapter_path(2).exists()
    assert "演示小说 第001章" in paths.chapter_path(1).read_text(encoding="utf-8")
    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.REVIEWING.value
    assert state["chapters"][1]["char_count"] > 0
```

- [ ] **Step 2: Verify test fails**

Run:

```powershell
python -m pytest tests/workers/test_writer.py -q
```

Expected: failures for missing `fiction_codex.agents` and writer signature mismatch.

- [ ] **Step 3: Implement backend**

Create `src/fiction_codex/agents.py`:

```python
from typing import Protocol

from pydantic import BaseModel, ConfigDict


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_name: str
    task: str
    chapter: int | None = None
    metadata: dict[str, object] = {}


class AgentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    score: int = 90
    metadata: dict[str, object] = {}


class AgentBackend(Protocol):
    def complete(self, request: AgentRequest) -> AgentResult:
        ...


class DeterministicAgentBackend:
    def complete(self, request: AgentRequest) -> AgentResult:
        chapter = request.chapter or 0
        title = str(request.metadata.get("book_title", "小说"))
        text = (
            f"{title} 第{chapter:03d}章\n\n"
            f"这是第{chapter:03d}章的确定性正文，用于验证流水线行为。\n"
            "本段保留中文文本、稳定格式、角色行动和章节钩子。\n"
            "章节结束时，下一处冲突已经被记录到交接文档。\n"
        )
        return AgentResult(text=text, score=90, metadata={"deterministic": True})
```

- [ ] **Step 4: Implement writer**

Replace `src/fiction_codex/workers/writer.py` with:

```python
from fiction_codex.agents import AgentBackend, AgentRequest
from fiction_codex.io.files import read_json, write_json, write_text
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


def write_batch(
    config: TaskConfig,
    task_paths: TaskPaths,
    chapter_numbers: list[int],
    backend: AgentBackend,
) -> None:
    state = read_json(task_paths.completed_chapters_path)
    chapters_by_number = {item["chapter"]: item for item in state["chapters"]}

    for chapter in chapter_numbers:
        record = chapters_by_number[chapter]
        record["status"] = ChapterStatus.DRAFTING.value
        result = backend.complete(
            AgentRequest(
                agent_name="Coase",
                task="write_chapter",
                chapter=chapter,
                metadata={"book_title": config.book_title, "title": record["title"]},
            )
        )
        write_text(task_paths.chapter_path(chapter), result.text)
        record["status"] = ChapterStatus.REVIEWING.value
        record["char_count"] = len(result.text)

    write_json(task_paths.completed_chapters_path, state)
```

- [ ] **Step 5: Verify writer tests pass**

Run:

```powershell
python -m pytest tests/workers/test_writer.py -q
```

Expected: test passes.

- [ ] **Step 6: Commit**

Run:

```powershell
git add src/fiction_codex/agents.py src/fiction_codex/workers/writer.py tests/workers/test_writer.py
git commit -m "feat: add deterministic agent writer"
```

---

### Task 5: Implement Quality Gate and Revision Routing

**Files:**
- Create: `src/fiction_codex/workers/quality_gate.py`
- Modify: `src/fiction_codex/workers/reviser.py`
- Test: `tests/workers/test_quality_gate.py`
- Test: `tests/workers/test_reviewers.py`

- [ ] **Step 1: Write failing quality tests**

Create `tests/workers/test_quality_gate.py`:

```python
from pathlib import Path

from fiction_codex.models.reviews import ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.quality_gate import run_quality_gate


def test_quality_gate_passes_clean_chapter(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("第一章\n这是干净的中文正文。\n", encoding="utf-8")

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.PASS
    assert report.score == 100
    assert (paths.quality_dir / "quality_report_batch_001.json").exists()


def test_quality_gate_fails_english_leak(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("第一章\nhello world\n", encoding="utf-8")

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.FAIL
    assert report.issues[0].code == "english-leak"


def test_quality_gate_warns_on_banned_phrase(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("第一章\n空气仿佛凝固。\n", encoding="utf-8")

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.WARN
    assert report.issues[0].code == "banned-phrase"
```

Replace `tests/workers/test_reviewers.py` with:

```python
from fiction_codex.models.reviews import ReviewIssue, ReviewReport, ReviewStatus
from fiction_codex.workers.reviser import choose_revision_mode


def test_choose_revision_mode_returns_noop_for_pass() -> None:
    report = ReviewReport(kind="quality", batch_label="batch_001", status=ReviewStatus.PASS)
    assert choose_revision_mode(report) == "none"


def test_choose_revision_mode_returns_revision_for_warn() -> None:
    report = ReviewReport(
        kind="quality",
        batch_label="batch_001",
        status=ReviewStatus.WARN,
        issues=[ReviewIssue(code="banned-phrase", message="Found banned phrase")],
    )
    assert choose_revision_mode(report) == "revise-batch"


def test_choose_revision_mode_returns_rewrite_for_fail() -> None:
    report = ReviewReport(
        kind="quality",
        batch_label="batch_001",
        status=ReviewStatus.FAIL,
        issues=[ReviewIssue(code="english-leak", message="Found English leak")],
    )
    assert choose_revision_mode(report) == "rewrite-batch"
```

- [ ] **Step 2: Verify tests fail**

Run:

```powershell
python -m pytest tests/workers/test_quality_gate.py tests/workers/test_reviewers.py -q
```

Expected: failures for missing `quality_gate.py` and old revision mode behavior.

- [ ] **Step 3: Implement quality gate**

Create `src/fiction_codex/workers/quality_gate.py`:

```python
import re

from fiction_codex.io.files import write_json
from fiction_codex.models.reviews import ReviewIssue, ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths

BANNED_PHRASES = ("某种", "微微", "嘴角微微", "不由自主", "空气仿佛凝固", "气氛一时之间")


def _batch_label(batch_id: int) -> str:
    return f"batch_{batch_id:03d}"


def run_quality_gate(task_paths: TaskPaths, batch_id: int, chapter_numbers: list[int]) -> ReviewReport:
    issues: list[ReviewIssue] = []
    for chapter in chapter_numbers:
        path = task_paths.chapter_path(chapter)
        if not path.exists():
            issues.append(ReviewIssue(code="missing-chapter", message="Chapter file is missing", chapter=f"{chapter:03d}", severity="error"))
            continue

        text = path.read_text(encoding="utf-8")
        if re.search(r"[A-Za-z]{2,}", text):
            issues.append(ReviewIssue(code="english-leak", message="Found unapproved English text", chapter=f"{chapter:03d}", severity="error"))

        for phrase in BANNED_PHRASES:
            if phrase in text:
                issues.append(ReviewIssue(code="banned-phrase", message=f"Found banned phrase: {phrase}", chapter=f"{chapter:03d}"))

        dash_count = text.count("——")
        thousand_chars = max(len(text) / 1000, 1)
        if dash_count / thousand_chars > 5:
            issues.append(ReviewIssue(code="dash-density", message="Em dash density exceeds threshold", chapter=f"{chapter:03d}"))

    status = ReviewStatus.PASS
    score = 100
    if any(issue.severity == "error" for issue in issues):
        status = ReviewStatus.FAIL
        score = 40
    elif issues:
        status = ReviewStatus.WARN
        score = 75

    report = ReviewReport(kind="quality", batch_label=_batch_label(batch_id), status=status, score=score, issues=issues)
    write_json(task_paths.quality_dir / f"quality_report_{report.batch_label}.json", report.model_dump(mode="json"))
    return report
```

- [ ] **Step 4: Implement revision routing**

Replace `src/fiction_codex/workers/reviser.py` with:

```python
from fiction_codex.models.reviews import ReviewReport, ReviewStatus


def choose_revision_mode(report: ReviewReport) -> str:
    if report.status == ReviewStatus.PASS:
        return "none"
    if report.status == ReviewStatus.WARN:
        return "revise-batch"
    return "rewrite-batch"
```

- [ ] **Step 5: Verify tests pass**

Run:

```powershell
python -m pytest tests/workers/test_quality_gate.py tests/workers/test_reviewers.py -q
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

Run:

```powershell
git add src/fiction_codex/workers/quality_gate.py src/fiction_codex/workers/reviser.py tests/workers/test_quality_gate.py tests/workers/test_reviewers.py
git commit -m "feat: add deterministic quality gate"
```

---

### Task 6: Implement Regression, Satellite Updates, and Handoff

**Files:**
- Create: `src/fiction_codex/workers/regression.py`
- Create: `src/fiction_codex/workers/satellite.py`
- Create: `src/fiction_codex/workers/handoff.py`
- Test: `tests/workers/test_regression_satellite.py`

- [ ] **Step 1: Write failing tests**

Create `tests/workers/test_regression_satellite.py`:

```python
from pathlib import Path

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus
from fiction_codex.models.reviews import ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.handoff import write_handoff
from fiction_codex.workers.regression import run_regression
from fiction_codex.workers.satellite import update_satellites


def _seed_state(paths: TaskPaths) -> None:
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter": chapter,
                    "title": f"第{chapter:03d}章",
                    "status": ChapterStatus.REVIEWING.value,
                    "deps": [] if chapter == 1 else [chapter - 1],
                    "char_count": 20,
                    "needs_human_review": False,
                }
                for chapter in range(1, 61)
            ]
        },
    )
    write_json(paths.rhythm_log_path, {"chapters": []})


def test_regression_passes_when_chapters_and_deps_exist(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(1).write_text("第一章\n正文", encoding="utf-8")
    paths.chapter_path(2).write_text("第二章\n正文", encoding="utf-8")

    report = run_regression(task_paths=paths, batch_id=1, chapter_numbers=[1, 2])

    assert report.status == ReviewStatus.PASS
    assert report.l1_passed is True
    assert report.l2_passed is True
    assert report.l3_passed is True
    assert (paths.quality_dir / "regression_batch_001.json").exists()


def test_satellite_update_archives_chapters_and_appends_rhythm(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(1).write_text("第一章\n正文", encoding="utf-8")

    update_satellites(task_paths=paths, batch_id=1, chapter_numbers=[1], needs_human_review=False)

    state = read_json(paths.completed_chapters_path)
    rhythm = read_json(paths.rhythm_log_path)
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value
    assert rhythm["chapters"][0]["chapter"] == 1
    assert (paths.quality_dir / "satellite_review_batch_001.json").exists()


def test_write_handoff_creates_bounded_summary(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    path = write_handoff(task_paths=paths, batch_id=1, chapter_numbers=[1, 2], token_limit=800)

    text = path.read_text(encoding="utf-8")
    assert "角色弧 delta" in text
    assert "Chapters: 1, 2" in text
    assert len(text.split()) < 800
```

- [ ] **Step 2: Verify tests fail**

Run:

```powershell
python -m pytest tests/workers/test_regression_satellite.py -q
```

Expected: failures for missing modules.

- [ ] **Step 3: Implement regression**

Create `src/fiction_codex/workers/regression.py`:

```python
from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.reviews import RegressionReport, ReviewIssue, ReviewStatus
from fiction_codex.paths import TaskPaths


def run_regression(task_paths: TaskPaths, batch_id: int, chapter_numbers: list[int]) -> RegressionReport:
    issues: list[ReviewIssue] = []
    state = read_json(task_paths.completed_chapters_path)
    records = {item["chapter"]: item for item in state["chapters"]}

    l1_passed = True
    for chapter in chapter_numbers:
        if not task_paths.chapter_path(chapter).exists():
            l1_passed = False
            issues.append(ReviewIssue(code="l1-missing-file", message="Chapter file missing", chapter=f"{chapter:03d}", severity="error"))

    l2_passed = True
    for chapter in chapter_numbers:
        for dep in records[chapter]["deps"]:
            if dep >= chapter:
                l2_passed = False
                issues.append(ReviewIssue(code="l2-invalid-dep", message="Dependency must point backward", chapter=f"{chapter:03d}", severity="error"))

    l3_passed = all(chapter in records for chapter in chapter_numbers)
    if not l3_passed:
        issues.append(ReviewIssue(code="l3-missing-state", message="Chapter missing from state", severity="error"))

    status = ReviewStatus.PASS if l1_passed and l2_passed and l3_passed else ReviewStatus.FAIL
    report = RegressionReport(
        batch_label=f"batch_{batch_id:03d}",
        status=status,
        l1_passed=l1_passed,
        l2_passed=l2_passed,
        l3_passed=l3_passed,
        issues=issues,
    )
    write_json(task_paths.quality_dir / f"regression_{report.batch_label}.json", report.model_dump(mode="json"))
    return report
```

- [ ] **Step 4: Implement satellite and handoff workers**

Create `src/fiction_codex/workers/satellite.py`:

```python
from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus
from fiction_codex.models.reviews import ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths


def update_satellites(task_paths: TaskPaths, batch_id: int, chapter_numbers: list[int], needs_human_review: bool) -> ReviewReport:
    state = read_json(task_paths.completed_chapters_path)
    rhythm = read_json(task_paths.rhythm_log_path)
    records = {item["chapter"]: item for item in state["chapters"]}

    for chapter in chapter_numbers:
        text = task_paths.chapter_path(chapter).read_text(encoding="utf-8")
        record = records[chapter]
        record["status"] = ChapterStatus.NEEDS_HUMAN_REVIEW.value if needs_human_review else ChapterStatus.ARCHIVED.value
        record["char_count"] = len(text)
        record["needs_human_review"] = needs_human_review
        rhythm["chapters"].append(
            {
                "chapter": chapter,
                "char_count": len(text),
                "tension_density": 0.5,
                "dialogue_ratio": 0.1,
                "hook": "deterministic",
            }
        )

    write_json(task_paths.completed_chapters_path, state)
    write_json(task_paths.rhythm_log_path, rhythm)
    report = ReviewReport(kind="satellite", batch_label=f"batch_{batch_id:03d}", status=ReviewStatus.PASS, score=100)
    write_json(task_paths.quality_dir / f"satellite_review_{report.batch_label}.json", report.model_dump(mode="json"))
    return report
```

Create `src/fiction_codex/workers/handoff.py`:

```python
from pathlib import Path

from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths


def write_handoff(task_paths: TaskPaths, batch_id: int, chapter_numbers: list[int], token_limit: int = 800) -> Path:
    chapters = ", ".join(str(chapter) for chapter in chapter_numbers)
    text = (
        f"# Handoff Batch {batch_id:03d}\n\n"
        f"Chapters: {chapters}\n\n"
        "- 角色弧 delta: deterministic pipeline update.\n"
        "- 伏笔变更: no new foreshadowing in MVP stub.\n"
        "- 尾锚 200 字: chapter text has been archived for the next batch.\n"
        "- 悬挂线索: continue with the next planned dependency.\n"
    )
    words = text.split()
    if len(words) > token_limit:
        text = " ".join(words[:token_limit])
    path = task_paths.handoff_path(batch_id)
    write_text(path, text)
    return path
```

- [ ] **Step 5: Verify tests pass**

Run:

```powershell
python -m pytest tests/workers/test_regression_satellite.py -q
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

Run:

```powershell
git add src/fiction_codex/workers/regression.py src/fiction_codex/workers/satellite.py src/fiction_codex/workers/handoff.py tests/workers/test_regression_satellite.py
git commit -m "feat: add regression satellite and handoff workers"
```

---

### Task 7: Implement Stage 2 Batch Orchestration

**Files:**
- Modify: `src/fiction_codex/orchestrator.py`
- Test: `tests/workers/test_stage2_batch.py`

- [ ] **Step 1: Write failing Stage 2 test**

Create `tests/workers/test_stage2_batch.py`:

```python
from pathlib import Path

from fiction_codex.agents import DeterministicAgentBackend
from fiction_codex.io.files import read_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.orchestrator import run_stage1, run_stage2_batch
from fiction_codex.paths import TaskPaths


def test_stage2_batch_archives_clean_batch(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    config = TaskConfig(task_dir=str(paths.root), source_txt=str(source), book_title="演示小说")
    run_stage1(config=config, task_paths=paths)

    run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1, 2],
        backend=DeterministicAgentBackend(),
    )

    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value
    assert state["chapters"][1]["status"] == ChapterStatus.ARCHIVED.value
    assert paths.handoff_path(1).exists()
    assert (paths.quality_dir / "quality_report_batch_001.json").exists()
    assert (paths.quality_dir / "regression_batch_001.json").exists()
    assert (paths.quality_dir / "satellite_review_batch_001.json").exists()
```

- [ ] **Step 2: Verify test fails**

Run:

```powershell
python -m pytest tests/workers/test_stage2_batch.py -q
```

Expected: failure for missing `run_stage1` or `run_stage2_batch`.

- [ ] **Step 3: Implement Stage 1 and Stage 2 batch functions**

Replace `src/fiction_codex/orchestrator.py` with:

```python
from pathlib import Path

from fiction_codex.agents import AgentBackend, DeterministicAgentBackend
from fiction_codex.io.files import write_json
from fiction_codex.models.pipeline import TaskConfig
from fiction_codex.models.reviews import ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.handoff import write_handoff
from fiction_codex.workers.ingestor import ingest_txt
from fiction_codex.workers.quality_gate import run_quality_gate
from fiction_codex.workers.regression import run_regression
from fiction_codex.workers.reviser import choose_revision_mode
from fiction_codex.workers.satellite import update_satellites
from fiction_codex.workers.stage1_assets import build_stage1_assets
from fiction_codex.workers.writer import write_batch


def run_stage1(config: TaskConfig, task_paths: TaskPaths) -> None:
    task_paths.ensure_dirs()
    write_json(task_paths.config_path, config.model_dump(mode="json"))
    ingest_txt(source_txt=Path(config.source_txt), task_paths=task_paths)
    build_stage1_assets(config=config, task_paths=task_paths)


def run_stage2_batch(
    config: TaskConfig,
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    backend: AgentBackend,
) -> None:
    write_batch(config=config, task_paths=task_paths, chapter_numbers=chapter_numbers, backend=backend)
    quality = run_quality_gate(task_paths=task_paths, batch_id=batch_id, chapter_numbers=chapter_numbers)
    revision_mode = choose_revision_mode(quality)
    needs_human_review = False
    if revision_mode == "rewrite-batch" and config.stage2_max_rewrites == 0:
        needs_human_review = True
    elif quality.status == ReviewStatus.FAIL:
        needs_human_review = True

    regression = run_regression(task_paths=task_paths, batch_id=batch_id, chapter_numbers=chapter_numbers)
    if regression.status == ReviewStatus.FAIL:
        raise RuntimeError(f"Regression failed for batch {batch_id:03d}")

    update_satellites(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        needs_human_review=needs_human_review,
    )
    write_handoff(task_paths=task_paths, batch_id=batch_id, chapter_numbers=chapter_numbers)


def run_pipeline(task_root: Path, source_txt: Path, book_title: str) -> None:
    config = TaskConfig(task_dir=str(task_root), source_txt=str(source_txt), book_title=book_title)
    paths = TaskPaths.from_root(task_root)
    backend = DeterministicAgentBackend()
    run_stage1(config=config, task_paths=paths)
    batch_id = 1
    for start in range(1, config.chapter_target + 1, config.batch_size):
        end = min(start + config.batch_size - 1, config.chapter_target)
        run_stage2_batch(
            config=config,
            task_paths=paths,
            batch_id=batch_id,
            chapter_numbers=list(range(start, end + 1)),
            backend=backend,
        )
        batch_id += 1
```

- [ ] **Step 4: Verify Stage 2 tests pass**

Run:

```powershell
python -m pytest tests/workers/test_stage2_batch.py -q
```

Expected: test passes.

- [ ] **Step 5: Commit**

Run:

```powershell
git add src/fiction_codex/orchestrator.py tests/workers/test_stage2_batch.py
git commit -m "feat: orchestrate stage two batches"
```

---

### Task 8: Implement Stage 3 Assembly and Validation

**Files:**
- Create: `src/fiction_codex/workers/assembly.py`
- Modify: `src/fiction_codex/orchestrator.py`
- Test: `tests/workers/test_assembly.py`

- [ ] **Step 1: Write failing assembly tests**

Create `tests/workers/test_assembly.py`:

```python
from pathlib import Path

import pytest

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembly import assemble_final_text, validate_final_state


def _complete_project(paths: TaskPaths) -> None:
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter": chapter,
                    "title": f"第{chapter:03d}章",
                    "status": ChapterStatus.ARCHIVED.value,
                    "deps": [] if chapter == 1 else [chapter - 1],
                    "char_count": 20,
                    "needs_human_review": False,
                }
                for chapter in range(1, 61)
            ]
        },
    )
    write_json(paths.rhythm_log_path, {"chapters": [{"chapter": chapter} for chapter in range(1, 61)]})
    write_json(paths.documents_dir / "foreshadowing_registry.json", {"items": []})
    for chapter in range(1, 61):
        paths.chapter_path(chapter).write_text(f"第{chapter:03d}章\n正文", encoding="utf-8")


def test_validate_final_state_rejects_incomplete_project(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    write_json(paths.completed_chapters_path, {"chapters": []})
    write_json(paths.rhythm_log_path, {"chapters": []})

    with pytest.raises(RuntimeError, match="Expected 60 completed chapters"):
        validate_final_state(task_paths=paths, chapter_target=60)


def test_assembly_writes_novel_final_with_60_separators(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    _complete_project(paths)

    output = assemble_final_text(config=config, task_paths=paths)

    text = output.read_text(encoding="utf-8")
    assert output == paths.final_text_path
    assert text.count("===== Chapter") == 60
    validation = read_json(paths.quality_dir / "final_validation.json")
    assert validation["chapter_count"] == 60
    assert validation["char_count_status"] == "WARN"
```

- [ ] **Step 2: Verify tests fail**

Run:

```powershell
python -m pytest tests/workers/test_assembly.py -q
```

Expected: failure for missing `assembly.py`.

- [ ] **Step 3: Implement assembly**

Create `src/fiction_codex/workers/assembly.py`:

```python
from pathlib import Path

from fiction_codex.io.files import read_json, write_json, write_text
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


def validate_final_state(task_paths: TaskPaths, chapter_target: int) -> None:
    state = read_json(task_paths.completed_chapters_path)
    chapters = state["chapters"]
    complete_statuses = {ChapterStatus.ARCHIVED.value, ChapterStatus.NEEDS_HUMAN_REVIEW.value}
    complete = [item for item in chapters if item["status"] in complete_statuses]
    if len(complete) != chapter_target:
        raise RuntimeError(f"Expected {chapter_target} completed chapters, found {len(complete)}")

    for chapter in range(1, chapter_target + 1):
        if not task_paths.chapter_path(chapter).exists():
            raise RuntimeError(f"Missing chapter file: {chapter:03d}")

    rhythm = read_json(task_paths.rhythm_log_path)
    if len(rhythm["chapters"]) != chapter_target:
        raise RuntimeError(f"Expected {chapter_target} rhythm entries, found {len(rhythm['chapters'])}")

    foreshadowing_path = task_paths.documents_dir / "foreshadowing_registry.json"
    if foreshadowing_path.exists():
        registry = read_json(foreshadowing_path)
        dangling = [item for item in registry.get("items", []) if item.get("status") == "DANGLING"]
        if dangling:
            raise RuntimeError("Foreshadowing registry contains DANGLING entries")


def assemble_final_text(config: TaskConfig, task_paths: TaskPaths) -> Path:
    validate_final_state(task_paths=task_paths, chapter_target=config.chapter_target)
    chunks: list[str] = []
    for chapter in range(1, config.chapter_target + 1):
        chunks.append(f"===== Chapter {chapter:03d} =====\n\n{task_paths.chapter_path(chapter).read_text(encoding='utf-8').strip()}")

    final_text = "\n\n".join(chunks) + "\n"
    write_text(task_paths.final_text_path, final_text)
    char_count = len(final_text)
    char_count_status = "PASS" if config.target_min_chars <= char_count <= config.target_max_chars else "WARN"
    write_json(
        task_paths.quality_dir / "final_validation.json",
        {
            "chapter_count": config.chapter_target,
            "char_count": char_count,
            "char_count_status": char_count_status,
            "output": str(task_paths.final_text_path),
        },
    )
    return task_paths.final_text_path
```

- [ ] **Step 4: Wire Stage 3 into orchestrator**

Modify `src/fiction_codex/orchestrator.py`:

```python
from fiction_codex.workers.assembly import assemble_final_text
```

Add this line at the end of `run_pipeline` after the Stage 2 loop:

```python
    assemble_final_text(config=config, task_paths=paths)
```

- [ ] **Step 5: Verify assembly tests pass**

Run:

```powershell
python -m pytest tests/workers/test_assembly.py -q
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

Run:

```powershell
git add src/fiction_codex/workers/assembly.py src/fiction_codex/orchestrator.py tests/workers/test_assembly.py
git commit -m "feat: assemble final novel text"
```

---

### Task 9: Update CLI Commands

**Files:**
- Modify: `src/fiction_codex/cli.py`
- Test: `tests/integration/test_pipeline_happy_path.py`

- [ ] **Step 1: Write failing CLI tests**

Replace `tests/integration/test_pipeline_happy_path.py` with:

```python
from pathlib import Path

from typer.testing import CliRunner

from fiction_codex.cli import app


def test_cli_has_run_validate_and_assemble_commands() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "run" in result.stdout
    assert "validate" in result.stdout
    assert "assemble" in result.stdout


def test_cli_run_creates_final_text(tmp_path: Path) -> None:
    runner = CliRunner()
    source = tmp_path / "source.txt"
    task_dir = tmp_path / "task"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "run",
            "--task-dir",
            str(task_dir),
            "--source",
            str(source),
            "--book-title",
            "演示小说",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "pipeline complete" in result.stdout
    assert (task_dir / "novel_final.txt").exists()
```

- [ ] **Step 2: Verify CLI tests fail**

Run:

```powershell
python -m pytest tests/integration/test_pipeline_happy_path.py -q
```

Expected: failure because CLI still uses positional old command parameters and lacks `validate`/`assemble`.

- [ ] **Step 3: Implement CLI**

Replace `src/fiction_codex/cli.py` with:

```python
from pathlib import Path

import typer

from fiction_codex.models.pipeline import TaskConfig
from fiction_codex.orchestrator import run_pipeline
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembly import assemble_final_text, validate_final_state

app = typer.Typer(no_args_is_help=True)


@app.command()
def run(
    task_dir: Path = typer.Option(..., "--task-dir"),
    source: Path = typer.Option(..., "--source"),
    book_title: str = typer.Option(..., "--book-title"),
) -> None:
    run_pipeline(task_root=task_dir, source_txt=source, book_title=book_title)
    typer.echo("pipeline complete")


@app.command()
def validate(
    task_dir: Path = typer.Option(..., "--task-dir"),
    chapter_target: int = typer.Option(60, "--chapter-target"),
) -> None:
    validate_final_state(task_paths=TaskPaths.from_root(task_dir), chapter_target=chapter_target)
    typer.echo("validation complete")


@app.command()
def assemble(
    task_dir: Path = typer.Option(..., "--task-dir"),
    source: Path = typer.Option("source.txt", "--source"),
    book_title: str = typer.Option("novel", "--book-title"),
) -> None:
    config = TaskConfig(task_dir=str(task_dir), source_txt=str(source), book_title=book_title)
    assemble_final_text(config=config, task_paths=TaskPaths.from_root(task_dir))
    typer.echo("assembly complete")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Verify CLI tests pass**

Run:

```powershell
python -m pytest tests/integration/test_pipeline_happy_path.py -q
```

Expected: all tests pass.

- [ ] **Step 5: Commit**

Run:

```powershell
git add src/fiction_codex/cli.py tests/integration/test_pipeline_happy_path.py
git commit -m "feat: expose mvp cli commands"
```

---

### Task 10: Remove Conflicting Old Tests and Run Full Suite

**Files:**
- Modify or delete outdated tests:
  - `tests/workers/test_assembler_exporter.py`
  - `tests/workers/test_planner.py`
- Modify: `README.md`

- [ ] **Step 1: Remove tests for non-MVP DOCX/planner behavior**

Run:

```powershell
git rm tests/workers/test_assembler_exporter.py tests/workers/test_planner.py
```

Expected: removed tests only cover replaced non-MVP behavior.

- [ ] **Step 2: Write README content**

Replace `README.md` with:

````markdown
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
````

- [ ] **Step 3: Run full suite**

Run:

```powershell
python -m pytest
```

Expected: all tests pass.

- [ ] **Step 4: Run CLI smoke manually**

Run:

```powershell
Set-Content -LiteralPath .\sample_source.txt -Encoding UTF8 -Value "第一章 起风了`n正文A"
fiction-codex run --task-dir .\out\demo --source .\sample_source.txt --book-title 演示小说
```

Expected: command exits 0 and prints `pipeline complete`.

- [ ] **Step 5: Verify generated final file**

Run:

```powershell
(Select-String -Path .\out\demo\novel_final.txt -Pattern "===== Chapter").Count
```

Expected: `60`.

- [ ] **Step 6: Clean smoke output**

Run:

```powershell
Remove-Item -LiteralPath .\sample_source.txt
Remove-Item -Recurse -LiteralPath .\out
```

Expected: only test and source changes remain in `git status`.

- [ ] **Step 7: Commit**

Run:

```powershell
git add README.md tests src
git commit -m "docs: document deterministic mvp pipeline"
```

---

## Self-Review Checklist

- Spec coverage: the plan covers restore, CLI, Stage 1, Pilot-ready backend, Stage 2 batches, quality gate, revision routing, regression, satellite files, handoff, Stage 3 assembly, README, and verification.
- Scope: the plan intentionally excludes real LLM calls, DOCX export, web UI, and subjective prose quality scoring.
- Type consistency: `TaskConfig`, `TaskPaths`, `ReviewStatus`, `ChapterStatus`, and worker signatures are consistent across tasks.
- Test-first workflow: every behavior-changing task starts with failing tests before implementation.
- Known MVP limitation: deterministic chapter text will trigger final character-count WARN, not BLOCKED, and this is persisted in `final_validation.json`.
