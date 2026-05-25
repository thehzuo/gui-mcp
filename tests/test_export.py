from __future__ import annotations

from web_gui_mcp.render.markdown_export import export_markdown
from web_gui_mcp.render.prompt_export import export_prompt
from web_gui_mcp.schema.artifact import ArtifactSpec


def test_markdown_and_prompt_exports_use_v03_spec() -> None:
    spec = ArtifactSpec.model_validate(
        {
            "v": "0.3",
            "artifact": "implementation_plan",
            "title": "Export Spec",
            "sections": [
                {
                    "kind": "summary",
                    "title": "Summary",
                    "items": [{"label": "Status", "value": "Ready"}],
                }
            ],
        }
    )
    markdown = export_markdown(spec)
    assert "# Export Spec" in markdown
    assert "**Status:** Ready" in markdown

    prompt = export_prompt(spec)
    assert "ArtifactSpec JSON" in prompt
    assert '"v": "0.3"' in prompt
