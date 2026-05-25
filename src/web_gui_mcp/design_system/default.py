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
    node_types = [
        "page",
        "hero",
        "section",
        "grid",
        "split",
        "stack",
        "panel",
        "card",
        "tabs",
        "accordion",
        "side_nav",
        "action_bar",
        "summary_strip",
        "metric_card",
        "callout",
        "checklist",
        "comparison_table",
        "risk_matrix",
        "timeline",
        "flow_diagram",
        "diff_review",
        "code_block",
        "source_list",
    ]
    return {
        node_type: ComponentContract(
            id=f"gui2.{node_type}",
            name=node_type.replace("_", " ").title(),
            view_node_type=node_type,
        )
        for node_type in node_types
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
            id="launch_readiness_dashboard.default",
            applies_to=["launch_readiness_dashboard", "eval_run_report", "agent_trace_explorer"],
            layout="dashboard_grid",
            first_screen=["summary", "matrix", "timeline"],
            section_map={"summary": "summary_strip", "matrix": "risk_matrix", "timeline": "timeline"},
        ),
    ]
    return {recipe.id: recipe for recipe in recipes}
