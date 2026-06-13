from __future__ import annotations

from web_gui_mcp.schema.design_system import (
    ArtifactRecipe,
    ComponentContract,
    DesignSystemManifest,
    DesignSystemPack,
    DesignSystemSource,
    DesignToken,
    LayoutRecipe,
    ThemeDefinition,
)
from web_gui_mcp.schema.view_tree import ALLOWED_NODE_TYPES


def default_pack() -> DesignSystemPack:
    tokens = {
        "color.surface.canvas": _token("#f6f7f9", "color"),
        "color.surface.panel": _token("#ffffff", "color"),
        "color.surface.raised": _token("#fbfcfd", "color"),
        "color.text.primary": _token("#15171a", "color"),
        "color.text.secondary": _token("#5d6673", "color"),
        "color.border.subtle": _token("#d8dde5", "color"),
        "color.accent.primary": _token("#1769e0", "color"),
        "color.accent.good": _token("#1f8f4d", "color"),
        "color.accent.warning": _token("#b36800", "color"),
        "color.accent.danger": _token("#c91f2c", "color"),
        "space.xs": _token("6px", "dimension"),
        "space.sm": _token("10px", "dimension"),
        "space.md": _token("16px", "dimension"),
        "space.lg": _token("24px", "dimension"),
        "space.xl": _token("34px", "dimension"),
        "radius.sm": _token("6px", "dimension"),
        "radius.md": _token("8px", "dimension"),
        "radius.lg": _token("10px", "dimension"),
        "font.family.sans": _token(
            '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Arial, sans-serif',
            "fontFamily",
        ),
        "font.family.mono": _token("ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace", "fontFamily"),
        "font.size.body": _token("15px", "fontSize"),
        "font.size.small": _token("13px", "fontSize"),
        "font.size.h1": _token("34px", "fontSize"),
        "font.size.h2": _token("21px", "fontSize"),
        "line_height.body": _token("1.55", "lineHeight"),
        "shadow.panel": _token("0 1px 2px rgba(15, 23, 42, .05)", "shadow"),
    }
    themes = {
        "light": ThemeDefinition(id="light", name="Light", tokens={}),
        "dark": ThemeDefinition(
            id="dark",
            name="Dark",
            tokens={
                "color.surface.canvas": _token("#111418", "color"),
                "color.surface.panel": _token("#191e25", "color"),
                "color.surface.raised": _token("#202631", "color"),
                "color.text.primary": _token("#f4f6f8", "color"),
                "color.text.secondary": _token("#a8b1bd", "color"),
                "color.border.subtle": _token("#303947", "color"),
            },
        ),
        "compact": ThemeDefinition(
            id="compact",
            name="Compact",
            tokens={
                "space.sm": _token("8px", "dimension"),
                "space.md": _token("12px", "dimension"),
                "space.lg": _token("18px", "dimension"),
                "font.size.body": _token("14px", "fontSize"),
            },
        ),
        "normal": ThemeDefinition(id="normal", name="Normal", tokens={}),
        "comfortable": ThemeDefinition(
            id="comfortable",
            name="Comfortable",
            tokens={"space.md": _token("18px", "dimension"), "space.lg": _token("28px", "dimension")},
        ),
        "presentation": ThemeDefinition(
            id="presentation",
            name="Presentation",
            tokens={
                "font.size.body": _token("18px", "fontSize"),
                "font.size.h1": _token("52px", "fontSize"),
                "font.size.h2": _token("28px", "fontSize"),
                "space.md": _token("22px", "dimension"),
                "space.lg": _token("36px", "dimension"),
            },
        ),
        "neutral_pro": ThemeDefinition(id="neutral_pro", name="Neutral Pro", tokens={}),
        "dense_engineering": ThemeDefinition(
            id="dense_engineering",
            name="Dense Engineering",
            tokens={
                "color.surface.canvas": _token("#f3f6fb", "color"),
                "color.accent.primary": _token("#2454c6", "color"),
                "font.size.body": _token("14px", "fontSize"),
            },
        ),
        "executive_brief": ThemeDefinition(
            id="executive_brief",
            name="Executive Brief",
            tokens={
                "font.size.h1": _token("42px", "fontSize"),
                "color.accent.primary": _token("#0f766e", "color"),
            },
        ),
        "editorial_research": ThemeDefinition(
            id="editorial_research",
            name="Editorial Research",
            tokens={
                "color.surface.canvas": _token("#f7f5f0", "color"),
                "color.accent.primary": _token("#7c3f20", "color"),
            },
        ),
        "editorial_gallery": ThemeDefinition(
            id="editorial_gallery",
            name="Editorial Gallery",
            tokens={
                "color.surface.canvas": _token("#faf9f5", "color"),
                "color.surface.panel": _token("#ffffff", "color"),
                "color.surface.raised": _token("#f0eee6", "color"),
                "color.text.primary": _token("#141413", "color"),
                "color.text.secondary": _token("#3d3d3a", "color"),
                "color.border.subtle": _token("#d1cfc5", "color"),
                "color.accent.primary": _token("#b85c3e", "color"),
                "color.accent.good": _token("#788c5d", "color"),
                "color.accent.warning": _token("#d97757", "color"),
                "font.family.sans": _token(
                    'system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif',
                    "fontFamily",
                ),
                "font.family.serif": _token('ui-serif, Georgia, "Times New Roman", Times, serif', "fontFamily"),
                "font.size.h1": _token("58px", "fontSize"),
                "font.size.h2": _token("28px", "fontSize"),
                "shadow.panel": _token("0 14px 36px rgba(20, 20, 19, .08)", "shadow"),
            },
        ),
    }
    return DesignSystemPack(
        id="gui2.default",
        name="GUI2 Default",
        version="0.3.0",
        source=DesignSystemSource(type="builtin", label="Bundled GUI2 default pack"),
        manifest=DesignSystemManifest(
            id="gui2.default",
            name="GUI2 Default",
            version="0.3.0",
            description="Bundled design system for deterministic GUI2 artifact rendering.",
        ),
        tokens=tokens,
        themes=themes,
        components=_components(),
        layouts={
            layout: LayoutRecipe(id=layout, name=layout.replace("_", " ").title())
            for layout in [
                "doc_with_sticky_nav",
                "split_inspector",
                "bento_brief",
                "dashboard_grid",
                "compare_and_decide",
                "timeline_plus_risks",
                "canvas_with_side_panel",
            ]
        },
        artifact_recipes=_recipes(),
    )


def _token(value: object, token_type: str) -> DesignToken:
    return DesignToken.model_validate({"$value": value, "$type": token_type})


def _components() -> dict[str, ComponentContract]:
    overrides = _component_overrides()
    return {
        node_type: ComponentContract(
            id=f"gui2.{node_type}",
            name=node_type.replace("_", " ").title(),
            view_node_type=node_type,
            **overrides.get(node_type, {}),
        )
        for node_type in sorted(ALLOWED_NODE_TYPES)
    }


def _component_overrides() -> dict[str, dict[str, object]]:
    tone_schema = {"type": "string", "enum": ["neutral", "good", "warning", "danger", "info"]}
    text_schema = {"type": "string", "maxLength": 160}
    return {
        "page": {
            "description": "Root canvas for the artifact. Children define the page composition.",
            "props_schema": {
                "type": "object",
                "properties": {
                    "layout": {"type": "string"},
                    "density": {"type": "string", "enum": ["compact", "normal", "comfortable", "presentation"]},
                },
            },
        },
        "hero": {
            "description": "First-screen artifact identity: title, subtitle, audience, density, and optional deterministic visual figure.",
            "props_schema": {
                "type": "object",
                "properties": {
                    "variant": {"type": "string", "enum": ["default", "editorial_index"]},
                    "figure": {"type": "string", "enum": ["md_html"]},
                },
            },
            "variants": {
                "default": {"figure": None},
                "editorial_index": {"figure": "md_html"},
            },
        },
        "section": {
            "description": "Bound content region. The renderer derives headings and stable DOM ids from the bound section.",
            "props_schema": {
                "type": "object",
                "properties": {
                    "layout": {"type": "string"},
                    "title": text_schema,
                    "hide_heading": {"type": "boolean"},
                },
            },
        },
        "section_nav_chips": {
            "description": "Compact anchor navigation. When bound to board data, columns become chips with card counts.",
            "props_schema": {"type": "object", "properties": {"variant": {"type": "string"}}},
        },
        "gallery_index": {
            "description": "Board renderer for editorial indexes. Board columns become numbered sections; cards become visual links.",
            "props_schema": {
                "type": "object",
                "properties": {"layout": {"type": "string", "enum": ["numbered_sections"]}},
            },
            "variants": {"numbered_sections": {"bind": "board section"}},
        },
        "tradeoff_grid": {
            "description": "Comparison renderer for option trade-offs and recommendations.",
            "props_schema": {"type": "object", "properties": {"variant": {"type": "string"}}},
        },
        "decision_card": {
            "description": "Focused decision or recommendation card. Prefer binding to available data or compact text props.",
            "props_schema": {
                "type": "object",
                "properties": {"title": text_schema, "body": {"type": "string", "maxLength": 600}, "tone": tone_schema},
            },
        },
        "evidence_card": {
            "description": "Evidence or citation card for research, review, and eval artifacts.",
            "props_schema": {
                "type": "object",
                "properties": {"title": text_schema, "body": {"type": "string", "maxLength": 600}, "tone": tone_schema},
            },
        },
        "assumption_ledger": {
            "description": "Compact card for assumptions, dependencies, and unresolved questions.",
            "props_schema": {
                "type": "object",
                "properties": {"title": text_schema, "body": {"type": "string", "maxLength": 600}, "tone": tone_schema},
            },
        },
        "inspector": {
            "description": "Secondary side panel for details, metadata, or review context.",
            "props_schema": {"type": "object", "properties": {"title": text_schema}},
        },
        "sticky_panel": {
            "description": "Sticky side region for controls, summaries, or navigation.",
            "props_schema": {"type": "object", "properties": {"variant": {"type": "string"}}},
        },
        "action_bar": {
            "description": "Container for copy/export/intent actions.",
            "props_schema": {"type": "object", "properties": {"layout": {"type": "string"}}},
        },
        "copy_as_json": {"description": "Button that copies JSON from the artifact state."},
        "copy_as_markdown": {"description": "Button that copies markdown from a template or bound data."},
        "copy_as_prompt": {"description": "Button that copies a prompt payload."},
        "emit_intent": {"description": "Button-like action that emits a compact intent payload."},
        "export_json": {"description": "Export action for JSON snapshots."},
        "export_html": {"description": "Export action for HTML snapshots."},
    }


def _recipes() -> dict[str, ArtifactRecipe]:
    recipes = [
        ArtifactRecipe(
            id="implementation_plan.default",
            applies_to=["implementation_plan"],
            layout="doc_with_sticky_nav",
            first_screen=["summary", "timeline", "checklist"],
            section_map={"summary": "summary_strip", "timeline": "timeline", "checklist": "checklist"},
        ),
        ArtifactRecipe(
            id="code_review_explainer.default",
            applies_to=["code_review_explainer"],
            layout="split_inspector",
            theme_defaults={"theme": "dense_engineering", "density": "compact"},
            first_screen=["summary", "diff_review", "checklist"],
            section_map={"summary": "summary_strip", "diff_review": "diff_review", "code": "code_block"},
        ),
        ArtifactRecipe(
            id="research_report.default",
            applies_to=["research_report"],
            layout="bento_brief",
            theme_defaults={"theme": "editorial_research"},
            first_screen=["summary", "source_list"],
            section_map={"summary": "summary_strip", "source_list": "source_list"},
        ),
        ArtifactRecipe(
            id="custom_editor.default",
            applies_to=["custom_editor"],
            layout="canvas_with_side_panel",
            first_screen=["summary", "board", "table"],
            section_map={"board": "grid", "table": "comparison_table"},
        ),
        ArtifactRecipe(
            id="design_variant_grid.default",
            applies_to=["design_variant_grid"],
            layout="bento_brief",
            theme_defaults={"theme": "editorial_gallery", "density": "compact"},
            first_screen=["board", "summary", "comparison"],
            section_map={"board": "gallery_index", "summary": "summary_strip", "comparison": "tradeoff_grid"},
            quality_rules=[
                "For board-backed libraries, use hero editorial_index, section_nav_chips, and gallery_index.",
                "Render board sections once; do not duplicate board cards into generic panels.",
            ],
        ),
        ArtifactRecipe(
            id="launch_readiness_dashboard.default",
            applies_to=["launch_readiness_dashboard", "eval_run_report", "agent_trace_explorer"],
            layout="dashboard_grid",
            first_screen=["summary", "matrix", "timeline"],
            section_map={"summary": "summary_strip", "matrix": "risk_matrix", "timeline": "timeline"},
        ),
    ]
    return {recipe.id: recipe for recipe in recipes}
