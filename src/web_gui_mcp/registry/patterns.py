from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from web_gui_mcp.schema.artifact import ArtifactSpec


@dataclass(frozen=True)
class PatternSummary:
    id: str
    name: str
    use_case: str
    description: str
    best_for: list[str]
    token_cost: str


@dataclass(frozen=True)
class ArtifactPattern:
    id: str
    name: str
    use_case: str
    description: str
    best_for: list[str]
    token_cost: str
    guidance: list[str]
    example_minimal: dict[str, Any]

    def summary(self) -> PatternSummary:
        return PatternSummary(
            id=self.id,
            name=self.name,
            use_case=self.use_case,
            description=self.description,
            best_for=self.best_for,
            token_cost=self.token_cost,
        )


PATTERNS: dict[str, ArtifactPattern] = {
    "implementation_plan": ArtifactPattern(
        id="implementation_plan",
        name="Implementation Plan",
        use_case="planning",
        description="Engineering plans, migrations, and agent work plans.",
        best_for=["phased delivery", "risk tracking", "engineering coordination"],
        token_cost="low",
        guidance=["Use summary, timeline, and checklist sections."],
        example_minimal={
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "MVP Implementation Plan",
            "sections": [
                {"kind": "summary", "items": [{"label": "Scope", "value": "Compiler MVP"}]},
                {"kind": "checklist", "title": "Done", "items": [{"text": "Tests pass"}]},
            ],
        },
    ),
    "code_review_explainer": ArtifactPattern(
        id="code_review_explainer",
        name="Code Review Explainer",
        use_case="code_review",
        description="PR reviews, bug-risk summaries, and implementation audits.",
        best_for=["review findings", "annotated diffs", "bug risk communication"],
        token_cost="medium",
        guidance=["Lead with severity and use diff_review for changed files."],
        example_minimal={
            "v": "0.3",
            "artifact": "code_review_explainer",
            "title": "Review Summary",
            "sections": [
                {"kind": "summary", "items": [{"label": "Findings", "value": "1 high risk", "tone": "danger"}]}
            ],
        },
    ),
    "research_report": ArtifactPattern(
        id="research_report",
        name="Research Report",
        use_case="research",
        description="Compact synthesis with evidence, tables, timelines, and sources.",
        best_for=["research synthesis", "evidence review", "source-backed summaries"],
        token_cost="medium",
        guidance=["Use tables for evidence and source_list for attribution."],
        example_minimal={
            "v": "0.3",
            "artifact": "research_report",
            "title": "Research Synthesis",
            "sections": [{"kind": "narrative", "title": "Notes", "body": "Evidence summary."}],
        },
    ),
}


def search_patterns(query: str = "", use_case: str | None = None, max_results: int = 5) -> list[PatternSummary]:
    normalized = query.casefold()
    matches: list[PatternSummary] = []
    for pattern in PATTERNS.values():
        haystack = " ".join([pattern.id, pattern.name, pattern.description, *pattern.best_for]).casefold()
        if use_case and pattern.use_case != use_case:
            continue
        if normalized and normalized not in haystack:
            continue
        matches.append(pattern.summary())
    return matches[:max_results]


def get_pattern(pattern_id: str) -> ArtifactPattern:
    try:
        return PATTERNS[pattern_id]
    except KeyError as exc:
        raise ValueError(f"Unknown artifact pattern: {pattern_id}") from exc


def artifact_schema(detail: str = "minimal") -> dict[str, Any]:
    schema = ArtifactSpec.model_json_schema()
    if detail == "minimal":
        return {
            "type": "object",
            "required": ["artifact", "title", "sections"],
            "properties": {
                "v": {"const": "0.3"},
                "artifact": schema["properties"]["artifact"],
                "title": schema["properties"]["title"],
                "sections": schema["properties"]["sections"],
            },
        }
    return schema
