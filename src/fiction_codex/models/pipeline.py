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

    chapter_number: int = Field(ge=1)
    title: str = ""
    status: ChapterStatus = ChapterStatus.PLANNED
    batch_number: int | None = Field(default=None, ge=1)
    source_start: int | None = Field(default=None, ge=0)
    source_end: int | None = Field(default=None, ge=0)
    target_chars: int | None = Field(default=None, ge=1)
    actual_chars: int | None = Field(default=None, ge=0)
    quality_score: int | None = Field(default=None, ge=0, le=100)
    needs_human_review: bool = False
    draft_path: str | None = None
    deps: list[int] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class BatchRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_number: int = Field(ge=1)
    chapter_numbers: list[int] = Field(default_factory=list)
    status: BatchStatus = BatchStatus.READY
    stage: PipelineStage = PipelineStage.STAGE_2
    rewrite_count: int = Field(default=0, ge=0)
    quality_score: int | None = Field(default=None, ge=0, le=100)
    handoff_path: str | None = None
    notes: list[str] = Field(default_factory=list)
