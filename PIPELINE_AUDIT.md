# GUI2 Studio Pipeline Audit

This document audits the current GUI2 studio rendering path. It explains what
is generated at each step, what each step receives, what it emits, and what
outcome it is responsible for.

## Current Pipeline

```txt
Querying model or caller
-> compact ArtifactSpec
-> MCP render_artifact tool
-> studio compiler provider
-> CompilerOutput { strategy, view_tree }
-> schema validation
-> semantic lint
-> design-system resolver
-> deterministic HTML renderer
-> artifact store
-> compact MCP response or static HTML opt-in
```

The governing rule is:

```txt
The model may choose composition.
The design system controls presentation.
The renderer controls implementation and safety.
```

## Step Audit

| Step | Owner | Input | Output | Outcome |
|---|---|---|---|---|
| 1. Intent packaging | Querying model or direct caller | User request, domain context, source data, desired audience, density, optional design-system preference | `ArtifactSpec` | The artifact is compressed into semantic data. No HTML is sent as the normal input. |
| 2. Tool boundary | MCP tool layer, `render_artifact` | `RenderArtifactInput`: `spec`, `delivery`, `quality`, `design_system`, `model`, `renderer_model`, `return_html_to_model` | Validated Pydantic input object | Invalid public input is rejected before compilation starts. |
| 3. Effective design selection | MCP orchestration | Explicit `design_system`, or `spec.design_system`, or `spec.density` | `DesignSystemSelection` | The render uses the caller's design choice when present; otherwise density defaults from the spec. |
| 4. Model configuration | MCP orchestration | `model` shortcut plus optional `renderer_model` config | `RendererModelConfig` | The compiler provider is selected, normally OpenAI studio mode in current local testing, with Ollama still available. |
| 5. Design-system lookup | Design-system store | `DesignSystemSelection.pack_id` | `DesignSystemPack` | The compiler receives only the available design vocabulary, not arbitrary component freedom. |
| 6. Design summary generation | Compiler support code | `DesignSystemPack`, token budget | `DesignSystemSummary` | The model gets a compact summary of allowed nodes, recipes, constraints, and section inventory context. |
| 7. Compiler prompt construction | Studio provider | `ArtifactSpec`, `DesignSystemSummary`, quality mode | Provider prompt | The prompt asks for `CompilerOutput` JSON only. It does not pass a deterministic `RenderPlan` as composition guidance. |
| 8. Studio model generation | OpenAI, Ollama, or stub provider | Compiler prompt | Raw model response | The model chooses the composition and produces JSON for `strategy` and `view_tree`. |
| 9. CompilerOutput validation | Provider schema layer | Raw JSON response | `CompilerOutput` or provider error | The response must validate as `{ strategy, view_tree }`. Invalid JSON gets one repair attempt, then fails closed. |
| 10. Strategy capture | Compiler | `CompilerOutput.strategy` | `CompilerStrategy` | A compact trace records layout intent, primary regions, omitted content, and notes without storing raw prompts or raw responses. |
| 11. ViewTree capture | Compiler | `CompilerOutput.view_tree` | `ViewTree` | The authoritative composition tree is captured after schema validation. This is still not HTML. |
| 12. Legacy RenderPlan derivation | Compiler compatibility layer | Validated `ViewTree`, `CompilerStrategy`, `ArtifactSpec` | Deprecated `RenderPlan` | Compatibility metadata is derived after compilation. It no longer guides model composition. |
| 13. Semantic lint | Lint layer | `ViewTree`, `ArtifactSpec`, `DesignSystemPack`, `DesignSystemSelection` | `LintResult` | The tree is checked for unresolved binds, disallowed nodes, incompatible semantic components, and empty data-rendering nodes. |
| 14. Design resolution | Design-system resolver | `DesignSystemPack`, `DesignSystemSelection` | `ResolvedDesignSystem` | Theme, density, mode, tokens, aliases, and warnings are resolved before HTML generation. |
| 15. HTML compilation | Deterministic renderer | `ArtifactSpec`, validated `ViewTree`, `ResolvedDesignSystem` | `RenderedArtifact`: `artifact_id`, HTML, byte size, warnings | The renderer emits the final static HTML, CSS variables, deterministic runtime, generated nav links, escaped text, and safe URLs. |
| 16. Safety enforcement | Renderer and schema | View nodes, props, bind paths, URLs, JSON state | Escaped HTML, sanitized attributes, CSP, safe JSON script | The model never emits HTML, CSS, JavaScript, event handlers, or arbitrary inline code. |
| 17. Artifact persistence | Artifact store | Normalized spec, strategy, view tree, derived render plan, design selection, renderer version, HTML snapshot, lint result | Stored artifact record | The artifact can be fetched, exported, rethemed, rerendered, or audited later. |
| 18. Compact MCP response | MCP output layer | Stored artifact, rendered HTML, delivery mode | `RenderArtifactOutput` | Default output returns `artifact_id`, `ui://gui2/artifacts/{artifact_id}`, lint, design metadata, and warnings. Full HTML is omitted unless explicitly requested. |
| 19. Resource fetch | MCP resource or `get_artifact` | `artifact_id` or `ui://gui2/artifacts/{artifact_id}` | HTML snapshot or structured artifact metadata | Consumers can retrieve the rendered page without forcing the model to receive the full HTML by default. |
| 20. Retheme or rerender | MCP tool layer | Existing artifact plus new design selection or rerender request | Updated stored artifact and compact response | Presentation can change through design-system selection while preserving the semantic spec and validated renderer path. |

## Generated Objects

| Object | Generated by | Purpose | Normal consumer |
|---|---|---|---|
| `ArtifactSpec` | Querying model or caller | Compact semantic source of truth for content and intent | MCP tool layer and compiler |
| `DesignSystemSelection` | Caller or MCP defaulting logic | Chooses pack, theme, mode, and density | Design resolver and stored artifact |
| `DesignSystemSummary` | Compiler support code | Compact design vocabulary for the model | Studio compiler provider |
| Raw provider response | OpenAI, Ollama, or stub provider | Temporary model output | Provider validation only |
| `CompilerOutput` | Studio compiler provider after validation | Combined model trace and composition result | Compiler |
| `CompilerStrategy` | Model, validated by schema | Compact audit/debug trace | Stored artifact and MCP outputs |
| `ViewTree` | Model, validated by schema | Authoritative component composition | Linter and renderer |
| `RenderPlan` | Compiler compatibility layer | Deprecated summary derived from `ViewTree` | Legacy tool outputs only |
| `LintResult` | Lint layer | Safety and semantic correctness report | MCP outputs and stored artifact |
| `ResolvedDesignSystem` | Design-system resolver | Concrete tokens, theme, mode, density, and warnings | Renderer |
| `RenderedArtifact` | Deterministic renderer | Static HTML plus artifact metadata | Store and optional static response |
| `StoredArtifact` | Artifact store | Durable snapshot for audit and retrieval | `get_artifact`, resource fetch, export, rerender |
| `RenderArtifactOutput` | MCP output layer | Compact response to the querying model | Remote model or Codex client |

## Current High-Quality Gallery Path

The recent HTML-effectiveness-style library output uses these semantic pieces:

| Piece | Input | Output | Outcome |
|---|---|---|---|
| Board section | `ArtifactSpec.sections[N].kind == "board"` with columns and cards | Board data bound through `/sections/N` | The content is structured as categories and examples rather than freeform prose. |
| Editorial hero | `hero` node with props like `variant: editorial_index` and `figure: md_html` | Hero with deterministic markdown/html visual figure | The first viewport looks like an editorial artifact index, not a generic dashboard. |
| Section nav chips | `section_nav_chips` node bound to the board section | Anchor links to generated gallery sections | The page gets compact navigation generated by the renderer. |
| Gallery index | `gallery_index` node bound to the board section | Numbered sections and visual cards | Board columns become sections; board cards become deterministic gallery cards. |
| Editorial gallery theme | `DesignSystemSelection.theme == "editorial_gallery"` | Typography, spacing, color, card, and hero styling | Presentation moves closer to the target reference while keeping model output compact. |

## Failure Behavior

| Failure | Detected by | Outcome |
|---|---|---|
| Unknown ViewTree node type | `ViewNode` schema | Validation fails before lint or render. |
| Unsafe props such as `html`, `style`, `css`, `script`, or event handlers | `ViewNode` schema and prompt contract | Validation fails or lint rejects the tree. |
| Unresolved bind path | Linter | Rendering is blocked with a compact error. |
| Semantic mismatch, such as `gallery_index` bound to non-board data | Linter | Rendering is blocked with a compact error. |
| Empty data-rendering component | Linter | Rendering is blocked before HTML generation. |
| Unsafe URL | Renderer URL sanitizer | The link is omitted or neutralized instead of rendered as executable code. |
| Invalid provider JSON | Provider validation | One repair retry is attempted, then compilation fails closed. |

## Code Map

| Area | Primary files |
|---|---|
| Public tool I/O | `src/web_gui_mcp/schema/tool_io.py` |
| Artifact semantic schema | `src/web_gui_mcp/schema/artifact.py` |
| Compiler output schema | `src/web_gui_mcp/schema/compiler.py` |
| ViewTree schema and allowlist | `src/web_gui_mcp/schema/view_tree.py` |
| MCP orchestration | `src/web_gui_mcp/mcp_tools.py` |
| Studio compiler flow | `src/web_gui_mcp/compiler/local_model.py` |
| OpenAI/Ollama/stub providers | `src/web_gui_mcp/compiler/model_providers.py` |
| Default design system | `src/web_gui_mcp/design_system/default.py` |
| Semantic lint | `src/web_gui_mcp/lint/artifact.py` |
| HTML renderer | `src/web_gui_mcp/render/artifact.py` |
| CSS generation | `src/web_gui_mcp/render/css.py` |
| Runtime JavaScript | `src/web_gui_mcp/render/runtime.py` |
| Artifact store | `src/web_gui_mcp/store/memory.py` |

## Audit Notes

- The compact-token contract is preserved: normal render responses return an
  artifact ID and `ui://` resource URI, not full HTML.
- `CompilerStrategy` is persisted as lightweight trace metadata.
- Raw model prompts, raw model responses, token usage, and secrets are not
  persisted in this pass.
- `RenderPlan` remains present only as derived compatibility metadata.
- The model has more influence over composition than the previous deterministic
  render-plan path, but the renderer still owns implementation and safety.
