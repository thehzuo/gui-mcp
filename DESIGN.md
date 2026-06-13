# GUI2 Artifact MCP Design

This repo now implements the v0.3 compiler architecture:

```txt
ArtifactSpec
-> studio model compiler
-> CompilerOutput { strategy, view_tree }
-> validated ViewTree + derived legacy RenderPlan metadata
-> DesignSystemPack resolver
-> deterministic HTML compiler
-> static HTML or ui:// resource
```

Core boundaries:

- The remote model emits compact semantic `ArtifactSpec` JSON.
- The configured studio model may choose composition by producing validated `CompilerOutput`.
- `CompilerOutput.strategy` is compact trace metadata; `CompilerOutput.view_tree` is authoritative.
- `RenderPlan` is deprecated compatibility metadata derived after ViewTree validation.
- The design system controls tokens, themes, component contracts, layouts, and recipes.
- The renderer controls HTML, CSS variables, escaping, CSP, and deterministic runtime behavior.

Implemented scope:

- Python 3.11+
- FastMCP tool/resource server
- Pydantic v2 v0.3 schemas
- strict ViewTree node allowlist, bind-path validation, and semantic bind lint
- bundled `gui2.default` design-system pack
- board-backed `section_nav_chips` and `gallery_index` primitives for editorial libraries
- component contract summaries for the studio prompt
- `design_variant_grid.default` recipe for artifact-library and variant-grid pages
- studio-only render mode
- stub test provider, OpenAI remote provider, and Ollama local provider
- fail-closed studio compilation with one validation repair retry
- in-memory and filesystem artifact stores
- compact default MCP responses with `ui://gui2/artifacts/{artifact_id}`
- pytest coverage for schemas, compilation, rendering, design-system tools, security, patching, exports, and resources

Out of scope for this pass:

- Figma REST import
- Figma MCP context import
- Code Connect scanning
- screenshot QA or visual repair loops
- arbitrary raw HTML/CSS/JavaScript rendering
