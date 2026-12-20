"""Tools the LLM can call (function calling). Every call is validated; bad calls return an error the model can fix."""
import json
import re
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationError

from .memory import Memory
from .schema import WorkMode

JOBS_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


class UpdatePrefsArgs(BaseModel):
    desired_roles: list[str] = []
    skills: list[str] = []
    locations: list[str] = []
    work_mode: Optional[WorkMode] = None
    min_salary_lpa: Optional[float] = Field(None, ge=0, le=500)
    seniority: Optional[Literal["intern", "junior", "mid", "senior"]] = None


class DealBreakerArgs(BaseModel):
    item: str = Field(min_length=2, max_length=60)


class SearchArgs(BaseModel):
    query: str = Field(min_length=2)
    max_results: int = Field(5, ge=1, le=10)


TOOLS = [
    {"type": "function", "function": {
        "name": "update_preferences",
        "description": "Save what the person WANTS (roles, skills, locations, work mode, salary, seniority). Call whenever they state a preference.",
        "parameters": {"type": "object", "properties": {
            "desired_roles": {"type": "array", "items": {"type": "string"}},
            "skills": {"type": "array", "items": {"type": "string"}},
            "locations": {"type": "array", "items": {"type": "string"}},
            "work_mode": {"type": "string", "enum": ["remote", "hybrid", "onsite", "any"]},
            "min_salary_lpa": {"type": "number"},
            "seniority": {"type": "string", "enum": ["intern", "junior", "mid", "senior"]}}}}},
    {"type": "function", "function": {
        "name": "add_deal_breaker",
        "description": "Remember something the person would NEVER take (an industry, company or kind of work). One item per call.",
        "parameters": {"type": "object", "properties": {"item": {"type": "string"}}, "required": ["item"]}}},
    {"type": "function", "function": {
        "name": "search_jobs",
        "description": "Search real job listings. Results automatically respect saved preferences and deal-breakers.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}, "max_results": {"type": "integer"}}, "required": ["query"]}}},
]


def _load_jobs() -> list[dict]:
    return json.loads(JOBS_PATH.read_text())


def _tokens(text: str) -> set[str]:
    return {t for t in text.lower().replace("/", " ").replace(",", " ").split() if len(t) > 2}


def search_jobs(query: str, memory: Memory, max_results: int = 5, jobs: list[dict] | None = None) -> list[dict]:
    p = memory.prefs
    jobs = _load_jobs() if jobs is None else jobs
    banned = [re.compile(rf"(?<!\w){re.escape(d)}(?!\w)") for d in p.deal_breakers]
    q = _tokens(query + " " + " ".join(p.desired_roles + p.skills))
    scored = []
    for j in jobs:
        blob = " ".join([j["title"], j["company"], j["industry"], j["description"]]).lower()
        if any(b.search(blob) for b in banned):                          # never show deal-breakers (whole words)
            continue
        if p.locations and j["location"].lower() not in p.locations and j["work_mode"] != "remote":
            continue
        if p.work_mode.value != "any" and j["work_mode"] != p.work_mode.value:
            continue
        if p.min_salary_lpa and j["salary_lpa"] < p.min_salary_lpa:
            continue
        if p.seniority and j["seniority"] != p.seniority:
            continue
        overlap = len(q & _tokens(j["title"] + " " + " ".join(j["skills"])))
        if overlap:
            scored.append((overlap, j))
    scored.sort(key=lambda x: -x[0])
    keep = ["id", "title", "company", "industry", "location", "work_mode", "salary_lpa", "seniority"]
    return [{k: j[k] for k in keep} for _, j in scored[:max_results]]


def run_tool(name: str, raw_args: str, memory: Memory) -> str:
    """Validate arguments, run the tool, always return a JSON string (errors included)."""
    try:
        args = json.loads(raw_args or "{}")
        if name == "update_preferences":
            a = UpdatePrefsArgs(**args)
            memory.update_prefs(**{k: (v.value if isinstance(v, WorkMode) else v) for k, v in a.model_dump().items()})
            return json.dumps({"ok": True, "preferences": json.loads(memory.prefs.model_dump_json())})
        if name == "add_deal_breaker":
            memory.add_deal_breaker(DealBreakerArgs(**args).item)
            return json.dumps({"ok": True, "deal_breakers": memory.prefs.deal_breakers})
        if name == "search_jobs":
            a = SearchArgs(**args)
            return json.dumps({"jobs": search_jobs(a.query, memory, a.max_results)})
        return json.dumps({"error": f"unknown tool '{name}'"})
    except (ValidationError, ValueError, TypeError) as err:      # invalid JSON / schema -> let the model retry
        return json.dumps({"error": f"invalid arguments: {str(err)[:300]}"})
