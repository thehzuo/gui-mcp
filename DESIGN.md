# GUI2 Artifact MCP Design

This repo now implements the v0.3 compiler architecture:

```txt
ArtifactSpec
-> studio model compiler
-> RenderPlan / validated ViewTree
-> DesignSystemPack resolver
-> deterministic HTML compiler
-> static HTML or ui:// resource
```

Core boundaries:

- The remote model emits compact semantic `ArtifactSpec` JSON.
- The configured studio model may choose composition by producing a validated `ViewTree`.
- The design system controls tokens, themes, component contracts, layouts, and recipes.
- The renderer controls HTML, CSS variables, escaping, CSP, and deterministic runtime behavior.

Implemented scope:

- Python 3.11+
- FastMCP tool/resource server
- Pydantic v2 v0.3 schemas
- strict ViewTree node allowlist and bind-path validation
- bundled `gui2.default` design-system pack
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
