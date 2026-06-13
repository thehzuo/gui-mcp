from __future__ import annotations

import json
from pathlib import Path

from web_gui_mcp.compiler.local_model import compile_artifact
from web_gui_mcp.design_system.resolver import resolve_design_system
from web_gui_mcp.design_system.store import DesignSystemStore
from web_gui_mcp.render.artifact import render_artifact_to_html
from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.model import RendererModelConfig
from web_gui_mcp.util.escape import attr, h

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "demo" / "index.html"


def main() -> int:
    output = DEFAULT_OUTPUT
    output.parent.mkdir(parents=True, exist_ok=True)
    for stale_page in output.parent.glob("*.html"):
        if stale_page != output:
            stale_page.unlink()

    design_store = DesignSystemStore()
    examples = sorted((ROOT / "examples" / "v0_3").glob("*.json"))
    cards: list[str] = []
    for path in examples:
        spec = ArtifactSpec.model_validate(json.loads(path.read_text(encoding="utf-8")))
        selection = spec.design_system or DesignSystemSelection(density=spec.density)
        pack = design_store.get(selection.pack_id)
        compiled = compile_artifact(
            spec=spec,
            pack=pack,
            selection=selection,
            model_config=RendererModelConfig(provider="stub"),
        )
        rendered = render_artifact_to_html(spec, compiled.view_tree, resolve_design_system(pack, selection))
        slug = path.with_suffix("").name.replace("_", "-")
        demo_path = output.parent / f"v03-{slug}.html"
        demo_path.write_text(rendered.html, encoding="utf-8")
        section_summary = ", ".join(dict.fromkeys(section.kind for section in spec.sections))
        cards.append(
            f"""
            <article class="demo-card">
              <div>
                <div class="demo-meta"><span>{h(spec.v)}</span><span>{h(spec.artifact.replace("_", " "))}</span><span>{h(selection.theme)}</span></div>
                <h2>{h(spec.title)}</h2>
                <p>{h(spec.subtitle or section_summary)}</p>
              </div>
              <a class="demo-open" href="{attr(demo_path.name)}" target="_blank" rel="noreferrer">Open full page</a>
              <iframe title="{attr(spec.title)} preview" src="{attr(demo_path.name)}" loading="lazy"></iframe>
              <code>{h(str(path.relative_to(ROOT)))}</code>
            </article>
            """
        )
    output.write_text(_gallery_html("".join(cards), len(examples)), encoding="utf-8")
    print(f"Wrote {output} with {len(examples)} artifacts")
    return 0


def _gallery_html(cards: str, count: int) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>GUI2 v0.3 Artifact Gallery</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: #f6f7f9; color: #15171a; font: 15px/1.55 -apple-system, BlinkMacSystemFont, "SF Pro Text", Arial, sans-serif; }}
    header, main {{ max-width: 1440px; margin: 0 auto; padding: 24px; }}
    header {{ border-bottom: 1px solid #d8dde5; }}
    h1 {{ margin: 0; font-size: clamp(2rem, 5vw, 4rem); line-height: 1.04; }}
    .intro {{ max-width: 760px; color: #5d6673; }}
    main {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 18px; }}
    .demo-card {{ display: grid; gap: 14px; padding: 16px; border: 1px solid #d8dde5; border-radius: 8px; background: #fff; }}
    .demo-meta {{ display: flex; flex-wrap: wrap; gap: 8px; color: #5d6673; font-size: 12px; }}
    .demo-card h2 {{ margin: 6px 0 0; }}
    .demo-card p {{ margin: 6px 0 0; color: #5d6673; }}
    .demo-open {{ justify-self: start; color: #1769e0; text-decoration: none; }}
    iframe {{ width: 100%; height: 520px; border: 1px solid #d8dde5; border-radius: 8px; background: #fff; }}
    code {{ color: #5d6673; }}
  </style>
</head>
<body>
  <header>
    <div class="demo-meta"><span>GUI2 v0.3</span><span>{count} examples</span></div>
    <h1>Artifact Compiler Gallery</h1>
    <p class="intro">Compact ArtifactSpec JSON compiled into validated CompilerOutput, themed by the bundled design system, and rendered as deterministic HTML.</p>
  </header>
  <main>{cards}</main>
</body>
</html>"""


if __name__ == "__main__":
    raise SystemExit(main())
