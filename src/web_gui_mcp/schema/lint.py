from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LintBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LintIssue(LintBaseModel):
    check: str
    severity: Literal["info", "warning", "error"]
    message: str
    path: str | None = None


class LintResult(LintBaseModel):
    ok: bool
    issues: list[LintIssue] = Field(default_factory=list)
