# web-gui-mcp Agent Guide

`web-gui-mcp` is a local stdio MCP server that compiles compact GUI2 v0.3
`ArtifactSpec` JSON into validated `CompilerOutput` with a studio model, then renders
deterministic HTML.

## Current Pipeline

```txt
ArtifactSpec
-> studio model compiler
-> CompilerOutput { strategy, view_tree }
-> validated/linted ViewTree + derived legacy RenderPlan metadata
-> DesignSystemPack resolver
-> deterministic HTML
-> static HTML or ui://gui2 resource
```

Remote agents should send compact semantic specs, not HTML. The studio model chooses
composition. The design system controls presentation. The renderer controls escaping,
CSP, runtime code, and safety.

## Tools

- `render_artifact`
- `get_artifact`
- `patch_artifact`
- `list_artifacts`
- `export_artifact`
- `get_artifact_schema`
- `compile_view_tree`
- `lint_view_tree`
- `list_design_systems`
- `get_design_system_summary`
- `get_local_model_status`
- `recommend_studio_model`
- `download_studio_model`
- `cancel_model_download`
- `list_themes`
- `preview_theme`
- `retheme_artifact`
- `rerender_artifact`

## Resources

- `ui://gui2/runtime/v0.3.css`
- `ui://gui2/runtime/v0.3.js`
- `ui://gui2/artifacts/{artifact_id}`

## Local Setup

Use Python 3.11+ and install the practical local studio model:

```bash
cd /Users/hzuo/src/gui-mcp
uv sync
ollama pull qwen2.5-coder:14b
uv run pytest
uv run ruff check .
```

Without `uv`:

```bash
cd /Users/hzuo/src/gui-mcp
python3.11 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
ollama pull qwen2.5-coder:14b
.venv/bin/pytest
.venv/bin/ruff check .
```

Render one example:

```bash
uv run python scripts/render_example.py examples/v0_3/implementation_plan.json /tmp/web-gui-plan.html
```

## Usage Guidance

Build compact v0.3 `ArtifactSpec` payloads with `artifact`, `title`, `audience`,
`density`, `sections`, optional `actions`, `sources`, deprecated `render_plan`, and
`design_system`. Do not include arbitrary JavaScript, raw CSS, inline event handlers,
raw HTML, or embedded `view_tree` in the spec.

Default rendering is studio-only and fail-closed. If Ollama is unavailable, the model
is not installed, or CompilerOutput validation fails after one repair retry, rendering
fails instead of falling back to deterministic composition. Use `model="stub"` only in
tests.

Default delivery returns compact metadata and a `ui://gui2/artifacts/{artifact_id}`
resource URI. Request `delivery="static_html"` or `return_html_to_model=true` only when
the caller explicitly needs full HTML in the tool response.

## Model Choice

Default local model: `qwen2.5-coder:14b`.

Larger quality targets for stronger machines are documented by
`recommend_studio_model`: `qwen3.6:27b` and `qwen3-coder-next:q4_K_M`.

## Important Files

- `src/web_gui_mcp/schema/`: v0.3 ArtifactSpec, CompilerOutput, ViewTree, design-system, and tool I/O schemas.
- `src/web_gui_mcp/compiler/`: studio model compiler and derived legacy RenderPlan helpers.
- `src/web_gui_mcp/design_system/`: bundled `gui2.default` design system and resolvers.
- `src/web_gui_mcp/render/`: deterministic HTML/CSS/runtime rendering.
- `src/web_gui_mcp/mcp_tools.py`: MCP tool handlers.
