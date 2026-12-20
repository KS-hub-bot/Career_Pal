"""The structured output of the whole agent: what the person wants. Everything is validated by Pydantic."""
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class WorkMode(str, Enum):
    remote = "remote"
    hybrid = "hybrid"
    onsite = "onsite"
    any = "any"


def _clean(items: list[str]) -> list[str]:
    seen, out = set(), []
    for s in items:
        s = s.strip().lower()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


class Preferences(BaseModel):
    desired_roles: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    work_mode: WorkMode = WorkMode.any
    min_salary_lpa: Optional[float] = Field(None, ge=0, le=500)
    seniority: Optional[Literal["intern", "junior", "mid", "senior"]] = None
    deal_breakers: list[str] = Field(default_factory=list)   # things the person will NEVER take

    @field_validator("desired_roles", "skills", "locations", "deal_breakers")
    @classmethod
    def normalise(cls, v):
        return _clean(v)
