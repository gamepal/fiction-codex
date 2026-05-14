from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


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
    backend: Literal["deterministic", "kimi", "openai-compatible"] = "deterministic"
    llm_model: str | None = None
    llm_base_url: str | None = None
    llm_api_key_env: str | None = None
    llm_temperature: float | None = Field(default=None, ge=0, le=2)
    max_completion_tokens: int | None = Field(default=None, ge=1)
    llm_timeout_seconds: float = Field(default=60.0, gt=0)
    llm_max_retries: int = Field(default=2, ge=0)
    llm_thinking: Literal["enabled", "disabled"] | None = None
    chapter_min_chars: int = Field(default=1100, ge=1)
    chapter_max_chars: int = Field(default=2500, ge=1)
    target_total_chars: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def validate_provider_and_word_budget(self) -> "TaskConfig":
        if self.target_min_chars > self.target_max_chars:
            raise ValueError("target_min_chars must be <= target_max_chars")
        if self.chapter_min_chars > self.chapter_max_chars:
            raise ValueError("chapter_min_chars must be <= chapter_max_chars")
        if self.chapter_max_chars * self.chapter_target < self.target_min_chars:
            raise ValueError("chapter_max_chars cannot reach target_min_chars")
        if self.chapter_min_chars * self.chapter_target > self.target_max_chars:
            raise ValueError("chapter_min_chars exceeds target_max_chars")
        if self.target_total_chars is not None and not (
            self.target_min_chars <= self.target_total_chars <= self.target_max_chars
        ):
            raise ValueError("target_total_chars must be inside target range")
        if self.backend == "openai-compatible":
            missing = [
                name
                for name, value in (
                    ("llm_model", self.llm_model),
                    ("llm_base_url", self.llm_base_url),
                    ("llm_api_key_env", self.llm_api_key_env),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    "openai-compatible backend requires " + ", ".join(missing)
                )
        if self.llm_thinking is not None and self.backend != "kimi":
            raise ValueError("llm_thinking is only supported for kimi backend")
        return self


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
