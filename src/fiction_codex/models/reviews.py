from enum import Enum

from pydantic import BaseModel, Field


class ReviewStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"


class ReviewIssue(BaseModel):
    code: str
    message: str
    chapter: str | None = None


class ReviewReport(BaseModel):
    kind: str
    batch_label: str
    status: ReviewStatus = ReviewStatus.FAIL
    score: int | None = None
    issues: list[ReviewIssue] = Field(default_factory=list)
