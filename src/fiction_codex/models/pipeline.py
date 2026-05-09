from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class PipelineStage(str, Enum):
    INGESTING = "ingesting"
    EXTRACTING = "extracting"
    PLANNING = "planning"
    WRITING = "writing"
    REVIEWING = "reviewing"
    ASSEMBLING = "assembling"
    EXPORTING = "exporting"
    COMPLETED = "completed"
    FAILED = "failed"


class ChapterState(str, Enum):
    PENDING = "pending"
    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    REVISING = "revising"
    PASSED = "passed"
    LOCKED = "locked"


class TaskConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_dir: str
    source_txt: str
    chapter_target: int = Field(default=60, ge=1)
    batch_size: int = Field(default=3, ge=1)
