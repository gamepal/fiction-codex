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
    severity: ReviewStatus = ReviewStatus.WARN
    chapter: str | None = None
    chapter_number: int | None = Field(default=None, ge=1)


class ReviewReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    batch_label: str
    status: ReviewStatus = ReviewStatus.FAIL
    score: int | None = Field(default=None, ge=0, le=100)
    issues: list[ReviewIssue] = Field(default_factory=list)
    summary: str = ""


class RegressionReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_label: str
    status: ReviewStatus = ReviewStatus.FAIL
    l1_passed: bool = False
    l2_passed: bool = False
    l3_passed: bool = False
    passed_checks: list[str] = Field(default_factory=list)
    failed_checks: list[ReviewIssue] = Field(default_factory=list)
    summary: str = ""
