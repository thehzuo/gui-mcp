from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.render.artifact import render_artifact_to_html
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "examples" / "v0_3" / "artifact_library.json"
DEFAULT_OUTPUT_DIR = ROOT / ".web-gui" / "artifacts"


def main() -> int:
    parser = argparse.ArgumentParser(description="Render linked pages for the v0.3 artifact library example.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    library = _load_spec(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    design_store = DesignSystemStore()
    written: list[Path] = []
    for column, card in _library_cards(library):
        href = _safe_relative_html(card["href"])
        spec = _spec_for_card(column, card)
        pack = design_store.get(spec.design_system.pack_id if spec.design_system else "gui2.default")
        selection = spec.design_system or DesignSystemSelection(density=spec.density)
        compiled = compile_artifact(
            spec=spec,
            pack=pack,
            selection=selection,
            model_config=RendererModelConfig(provider="stub"),
        )
        rendered = render_artifact_to_html(spec, compiled.view_tree, resolve_design_system(pack, selection))
        output_path = args.output_dir / href
        output_path.write_text(rendered.html, encoding="utf-8")
        written.append(output_path)

    print(f"Wrote {len(written)} linked artifact pages to {args.output_dir}")
    for path in written:
        print(path)
    return 0


def _library_cards(spec: ArtifactSpec) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    for section in spec.sections:
        data = section.model_dump(mode="json")
        if data.get("kind") == "board":
            return [
                (column, card)
                for column in data.get("columns", [])
                for card in column.get("cards", [])
                if card.get("href")
            ]
    raise ValueError("Artifact library spec must contain a board section with cards.")


def _load_spec(path: Path) -> ArtifactSpec:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return ArtifactSpec.model_validate(payload.get("spec", payload))


def _safe_relative_html(href: str) -> str:
    if "/" in href or "\\" in href or href.startswith(".") or not href.endswith(".html"):
        raise ValueError(f"Unsafe artifact library href: {href}")
    return href


def _spec_for_card(column: dict[str, Any], card: dict[str, Any]) -> ArtifactSpec:
    artifact = _artifact_kind(column, card)
    title = str(card["title"])
    subtitle = str(card.get("body") or column.get("description") or "")
    theme = _theme_for(column, artifact)
    payload = {
        "v": "0.3",
        "artifact": artifact,
        "title": title,
        "subtitle": subtitle[:240],
        "audience": _audience_for(column, artifact),
        "density": "compact",
        "sections": _sections_for_card(column, card, artifact),
        "actions": [{"kind": "copy_as_json", "label": "Copy artifact JSON", "data_path": "/"}],
        "sources": [],
        "design_system": {
            "pack_id": "gui2.default",
            "theme": theme,
            "mode": "light",
            "density": "compact",
            "policy": "guided",
        },
    }
    return ArtifactSpec.model_validate(payload)


def _artifact_kind(column: dict[str, Any], card: dict[str, Any]) -> str:
    column_id = str(column.get("id") or "")
    card_id = str(card.get("id") or "")
    if column_id == "code-review" or card_id in {"annotated-pr", "pr-writeup", "module-map"}:
        return "code_review_explainer"
    if column_id == "design" or card_id in {"visual-directions", "living-system", "variants"}:
        return "design_variant_grid"
    if column_id == "research" or card_id == "feature-explainer":
        return "research_report"
    if card_id == "status":
        return "launch_readiness_dashboard"
    if column_id in {"prototyping", "editors"}:
        return "custom_editor"
    return "implementation_plan"


def _theme_for(column: dict[str, Any], artifact: str) -> str:
    column_id = str(column.get("id") or "")
    if artifact == "code_review_explainer":
        return "dense_engineering"
    if artifact == "research_report":
        return "editorial_research"
    if artifact == "design_variant_grid":
        return "editorial_gallery"
    if column_id in {"editors", "prototyping"}:
        return "neutral_pro"
    return "executive_brief" if artifact == "implementation_plan" else "neutral_pro"


def _audience_for(column: dict[str, Any], artifact: str) -> str:
    if artifact == "code_review_explainer":
        return "reviewer"
    if artifact == "design_variant_grid":
        return "designer"
    if artifact == "research_report":
        return "team"
    if artifact == "custom_editor":
        return "engineer"
    return "team"


def _sections_for_card(column: dict[str, Any], card: dict[str, Any], artifact: str) -> list[dict[str, Any]]:
    title = str(card["title"])
    body = str(card.get("body") or "")
    column_title = str(column.get("title") or "Library")
    sections: list[dict[str, Any]] = [
        {
            "kind": "summary",
            "title": "At a glance",
            "items": [
                {"label": "Category", "value": column_title, "tone": "neutral"},
                {"label": "Artifact", "value": title, "tone": card.get("tone", "neutral")},
                {"label": "Generated", "value": str(card.get("href") or ""), "tone": "info"},
            ],
        },
        {
            "kind": "narrative",
            "title": "Intent",
            "body": f"{body} This page is generated from the library card as a standalone artifact target.",
        },
    ]
    if artifact == "code_review_explainer":
        sections.extend(_code_review_sections(title))
    elif artifact == "design_variant_grid":
        sections.append(_variant_board(title))
    elif artifact == "research_report":
        sections.extend(_research_sections(title))
    elif artifact == "launch_readiness_dashboard":
        sections.extend(_dashboard_sections())
    elif artifact == "custom_editor":
        sections.extend(_editor_sections(title))
    else:
        sections.extend(_plan_sections())
    return sections


def _code_review_sections(title: str) -> list[dict[str, Any]]:
    return [
        {
            "kind": "diff_review",
            "title": "Review Surface",
            "files": [
                {
                    "path": f"src/{title.lower().replace(' ', '_')}.py",
                    "hunks": [
                        {
                            "header": "@@ generated artifact demo @@",
                            "lines": [
                                {"type": "context", "old_line": 1, "new_line": 1, "text": "def handle_request(payload):"},
                                {"type": "remove", "old_line": 2, "text": "    return render(payload)"},
                                {"type": "add", "new_line": 2, "text": "    return render_with_audit(payload)"},
                            ],
                        }
                    ],
                    "annotations": [{"severity": "warning", "comment": "Focus review on the data boundary and fallback path."}],
                }
            ],
        },
        {
            "kind": "checklist",
            "title": "Reviewer Checks",
            "items": [
                {"text": "Validate the changed control flow.", "priority": "high"},
                {"text": "Check empty and error states.", "priority": "medium"},
                {"text": "Confirm docs match behavior.", "checked": True, "priority": "low"},
            ],
        },
    ]


def _variant_board(title: str) -> dict[str, Any]:
    return {
        "kind": "board",
        "title": "Variants",
        "columns": [
            {
                "id": "baseline",
                "title": "Baseline",
                "description": "The conservative version optimized for scan speed.",
                "cards": [{"id": "baseline", "title": title, "body": "Dense, direct, and implementation-ready.", "tone": "neutral"}],
            },
            {
                "id": "expressive",
                "title": "Expressive",
                "description": "The higher-signal version optimized for review and selection.",
                "cards": [{"id": "expressive", "title": f"{title} variant", "body": "More visual hierarchy and stronger affordances.", "tone": "good"}],
            },
        ],
    }


def _research_sections(title: str) -> list[dict[str, Any]]:
    return [
        {
            "kind": "flow",
            "title": "Evidence Path",
            "nodes": [
                {"id": "question", "label": "Question", "description": title},
                {"id": "sources", "label": "Sources", "description": "Collect relevant code, docs, and examples."},
                {"id": "claim", "label": "Claim", "description": "Summarize what the evidence supports."},
            ],
            "edges": [{"from": "question", "to": "sources"}, {"from": "sources", "to": "claim"}],
        },
        {
            "kind": "callout",
            "title": "Research Note",
            "body": "The generated page keeps the evidence path visible instead of burying it in prose.",
            "tone": "info",
        },
    ]


def _dashboard_sections() -> list[dict[str, Any]]:
    return [
        {
            "kind": "matrix",
            "title": "Readiness Matrix",
            "x_axis": "Confidence",
            "y_axis": "Impact",
            "cells": [
                {"x": "High", "y": "High", "label": "Ready to ship", "tone": "good"},
                {"x": "Low", "y": "High", "label": "Needs owner", "tone": "warning"},
                {"x": "Low", "y": "Low", "label": "Monitor", "tone": "neutral"},
            ],
        },
        {
            "kind": "timeline",
            "title": "Next Pass",
            "events": [
                {"label": "Collect status", "status": "done"},
                {"label": "Review slips", "status": "active"},
                {"label": "Publish update", "status": "planned"},
            ],
        },
    ]


def _editor_sections(title: str) -> list[dict[str, Any]]:
    return [
        {
            "kind": "table",
            "title": "Editable State",
            "columns": [{"key": "field", "label": "Field"}, {"key": "value", "label": "Value"}],
            "rows": [
                {"field": "Artifact", "value": title},
                {"field": "Mode", "value": "Review"},
                {"field": "Output", "value": "Copyable JSON"},
            ],
        },
        {
            "kind": "checklist",
            "title": "Editor Controls",
            "items": [
                {"text": "Edit state locally.", "priority": "medium"},
                {"text": "Validate dependencies.", "priority": "high"},
                {"text": "Copy final state back to the agent.", "priority": "high"},
            ],
        },
    ]


def _plan_sections() -> list[dict[str, Any]]:
    return [
        {
            "kind": "comparison",
            "title": "Options",
            "options": [
                {
                    "id": "fast",
                    "label": "Fast pass",
                    "summary": "Use the existing renderer primitive and tune copy.",
                    "recommendation": "maybe",
                },
                {
                    "id": "durable",
                    "label": "Durable pass",
                    "summary": "Add a reusable component contract and test it.",
                    "recommendation": "yes",
                },
            ],
        },
        {
            "kind": "checklist",
            "title": "Acceptance",
            "items": [
                {"text": "Generated artifact has a stable URL.", "checked": True, "priority": "medium"},
                {"text": "Renderer output is deterministic.", "checked": True, "priority": "high"},
                {"text": "The page can be opened from the library.", "priority": "high"},
            ],
        },
    ]


if __name__ == "__main__":
    raise SystemExit(main())
