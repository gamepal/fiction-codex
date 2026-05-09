from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ReviewStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    chapter: str | None = None


class ReviewReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    batch_label: str
    status: ReviewStatus = ReviewStatus.FAIL
    score: int | None = Field(default=None, ge=0, le=100)
    issues: list[ReviewIssue] = Field(default_factory=list)
