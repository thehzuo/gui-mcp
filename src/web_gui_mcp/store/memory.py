from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from web_gui_mcp.schema.artifact import ArtifactSpec
from web_gui_mcp.schema.compiler import CompilerStrategy
from web_gui_mcp.schema.design_system import DesignSystemSelection
from web_gui_mcp.schema.lint import LintResult
from web_gui_mcp.schema.render_plan import RenderPlan
from web_gui_mcp.schema.view_tree import ViewTree
from web_gui_mcp.store.ids import artifact_id_for_payload


class StoredArtifact(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    artifact_id: str
    created_at: datetime
    updated_at: datetime
    spec: ArtifactSpec
    render_plan: RenderPlan | None = None
    compiler_strategy: CompilerStrategy | None = None
    view_tree: ViewTree | None = None
    design_system_selection: DesignSystemSelection
    design_system_pack_id: str
    design_system_pack_version: str
    renderer_version: str
    html_snapshot: str
    lint_result: LintResult | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    revision: int = 1


class MemoryArtifactStore:
    def __init__(self) -> None:
        self._artifacts: dict[str, StoredArtifact] = {}

    def save(
        self,
        *,
        spec: ArtifactSpec,
        render_plan: RenderPlan | None,
        compiler_strategy: CompilerStrategy | None,
        view_tree: ViewTree | None,
        design_system_selection: DesignSystemSelection,
        design_system_pack_id: str,
        design_system_pack_version: str,
        renderer_version: str,
        html_snapshot: str,
        lint_result: LintResult | None,
        metadata: dict[str, Any] | None = None,
        artifact_id: str | None = None,
    ) -> StoredArtifact:
        now = datetime.now(UTC)
        resolved_id = artifact_id or artifact_id_for_payload(
            {
                "spec": spec.model_dump(mode="json", by_alias=True),
                "compiler_strategy": compiler_strategy.model_dump(mode="json", by_alias=True)
                if compiler_strategy
                else None,
                "view_tree": view_tree.model_dump(mode="json", by_alias=True) if view_tree else None,
                "design_system": design_system_selection.model_dump(mode="json", by_alias=True),
            }
        )
        existing = self._artifacts.get(resolved_id)
        stored = StoredArtifact(
            artifact_id=resolved_id,
            created_at=existing.created_at if existing else now,
            updated_at=now,
            spec=spec,
            render_plan=render_plan,
            compiler_strategy=compiler_strategy,
            view_tree=view_tree,
            design_system_selection=design_system_selection,
            design_system_pack_id=design_system_pack_id,
            design_system_pack_version=design_system_pack_version,
            renderer_version=renderer_version,
            html_snapshot=html_snapshot,
            lint_result=lint_result,
            metadata=metadata or {},
            revision=existing.revision + 1 if existing else 1,
        )
        self._artifacts[resolved_id] = stored
        return stored

    def replace(self, artifact_id: str, **kwargs: Any) -> StoredArtifact:
        if artifact_id not in self._artifacts:
            raise KeyError(f"Unknown artifact_id: {artifact_id}")
        return self.save(artifact_id=artifact_id, **kwargs)

    def get(self, artifact_id: str) -> StoredArtifact | None:
        return self._artifacts.get(artifact_id)

    def list(self, limit: int = 20) -> list[StoredArtifact]:
        return sorted(self._artifacts.values(), key=lambda item: item.updated_at, reverse=True)[:limit]

    def clear(self) -> None:
        self._artifacts.clear()
