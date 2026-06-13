from __future__ import annotations

import argparse
import json
from pathlib import Path

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.render.artifact import render_artifact_to_html
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import (
    DEFAULT_OLLAMA_STUDIO_MODEL,
    DEFAULT_OPENAI_STUDIO_MODEL,
    RendererModelConfig,
)


def render_example_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render an ArtifactSpec JSON file to HTML.")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--model", choices=["auto", "stub", "ollama", "openai"], default="auto")
    parser.add_argument("--renderer-model", default=None)
    parser.add_argument("--theme", default="neutral_pro")
    parser.add_argument("--mode", default="light")
    args = parser.parse_args(argv)

    spec = ArtifactSpec.model_validate(json.loads(args.input.read_text(encoding="utf-8")))
    design_store = DesignSystemStore()
    selection = spec.design_system or DesignSystemSelection(theme=args.theme, mode=args.mode, density=spec.density)
    pack = design_store.get(selection.pack_id)
    model_name = args.renderer_model
    if model_name is None and args.model == "ollama":
        model_name = DEFAULT_OLLAMA_STUDIO_MODEL
    if model_name is None and args.model in {"auto", "openai"}:
        model_name = DEFAULT_OPENAI_STUDIO_MODEL
    renderer_model = (
        RendererModelConfig(provider=args.model, model=model_name)
        if model_name is not None
        else RendererModelConfig(provider=args.model)
    )
    compiled = compile_artifact(
        spec=spec,
        pack=pack,
        selection=selection,
        model_config=renderer_model,
    )
    rendered = render_artifact_to_html(
        spec,
        compiled.view_tree,
        resolve_design_system(pack, selection),
    )
    args.output.write_text(rendered.html, encoding="utf-8")
    print(f"Wrote {args.output} ({rendered.byte_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(render_example_main())
