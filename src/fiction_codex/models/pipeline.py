from enum import Enum

from pydantic import BaseModel, Field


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
    task_dir: str
    source_txt: str
    chapter_target: int = 60
    batch_size: int = 3
