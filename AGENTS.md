# AGENTS.md

## Project

This repo implements `web-gui-mcp`, a Python MCP server that compiles compact
`ArtifactSpec` JSON into rich HTML artifacts and optional MCP App-style resources.

## Commands

- Install: `uv sync`
- Test: `uv run pytest`
- Smoke tests: `uv run pytest tests/test_chromium_smoke.py`
- Lint: `uv run ruff check .`
- Dev server: `uv run web-gui-mcp`
- Render example: `uv run python scripts/render_example.py examples/v0_3/implementation_plan.json /tmp/web-gui-plan.html`

## Engineering Rules

- Prefer small pure functions.
- Validate all external inputs with Pydantic.
- Escape all model-provided text before rendering HTML.
- Do not render arbitrary model-provided JavaScript.
- Remote agents emit compact v0.3 `ArtifactSpec`; studio compiler output is validated `CompilerOutput`.
- Treat `RenderPlan` as deprecated metadata derived from the validated `ViewTree`, not as model input.
- Design systems control tokens, themes, components, layouts, and recipes.
- Renderer controls HTML, CSS variables, escaping, CSP, and deterministic runtime code.
- Do not add Figma import or Code Connect scanning in this pass unless explicitly requested.
- Keep the renderer deterministic.
- Add or update tests for behavior changes.
- Keep dependencies minimal.
- Use `html.escape` or the project escaping helper for text nodes and attributes.
- Use the dedicated helper for JSON embedded inside `<script type="application/json">`.

## Done Means

- Tests pass.
- Example artifacts render.
- Security tests pass.
- README remains accurate.
