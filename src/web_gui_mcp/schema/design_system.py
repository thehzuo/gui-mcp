from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from web_gui_mcp.schema.render_plan import LayoutKind
from web_gui_mcp.schema.view_tree import ALLOWED_NODE_TYPES


class DesignSystemBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, serialize_by_alias=True)


SelectionDensity = Literal["compact", "normal", "comfortable", "presentation"]


class DesignSystemSelection(DesignSystemBaseModel):
    pack_id: str = Field(default="gui2.default", max_length=120)
    version: str | None = Field(default=None, max_length=80)
    theme: str = Field(default="neutral_pro", max_length=80)
    mode: str = Field(default="light", max_length=80)
    density: SelectionDensity = "normal"
    recipe: str | None = Field(default=None, max_length=120)
    policy: Literal["locked", "guided", "generative"] = "guided"


class DesignSystemSource(DesignSystemBaseModel):
    type: Literal["builtin", "local", "imported"] = "builtin"
    label: str | None = Field(default=None, max_length=200)
    path: str | None = Field(default=None, max_length=1_000)


class DesignSystemManifest(DesignSystemBaseModel):
    id: str
    name: str
    version: str
    description: str | None = None


class DesignToken(DesignSystemBaseModel):
    value: Any = Field(alias="$value")
    type: Literal[
        "color",
        "dimension",
        "number",
        "fontFamily",
        "fontSize",
        "fontWeight",
        "lineHeight",
        "shadow",
        "border",
        "opacity",
        "string",
        "boolean",
    ] = Field(alias="$type")
    description: str | None = Field(default=None, alias="$description")
    extensions: dict[str, Any] = Field(default_factory=dict, alias="$extensions")


class ThemeDefinition(DesignSystemBaseModel):
    id: str = Field(max_length=80)
    name: str = Field(max_length=120)
    tokens: dict[str, DesignToken] = Field(default_factory=dict)


class ComponentContract(DesignSystemBaseModel):
    id: str = Field(max_length=120)
    name: str = Field(max_length=120)
    view_node_type: str
    description: str | None = Field(default=None, max_length=600)
    props_schema: dict[str, Any] = Field(default_factory=dict)
    variants: dict[str, dict[str, Any]] = Field(default_factory=dict)
    provenance: dict[str, Any] = Field(default_factory=dict)

    @field_validator("view_node_type")
    @classmethod
    def validate_view_node_type(cls, value: str) -> str:
        if value not in ALLOWED_NODE_TYPES:
            raise ValueError(f"Unknown component view_node_type: {value}")
        return value


class LayoutRecipe(DesignSystemBaseModel):
    id: LayoutKind
    name: str
    description: str | None = None
    regions: list[str] = Field(default_factory=list)


class ArtifactRecipe(DesignSystemBaseModel):
    id: str = Field(max_length=120)
    applies_to: list[str] = Field(min_length=1, max_length=16)
    layout: LayoutKind
    theme_defaults: dict[str, str] = Field(default_factory=dict)
    first_screen: list[str] = Field(default_factory=list, max_length=12)
    section_map: dict[str, str] = Field(default_factory=dict)
    quality_rules: list[str] = Field(default_factory=list, max_length=20)


class DesignSystemConstraints(DesignSystemBaseModel):
    allowed_nodes: list[str] = Field(default_factory=lambda: sorted(ALLOWED_NODE_TYPES))
    max_tree_depth: int = Field(default=12, ge=1, le=32)
    allow_raw_html: bool = False
    allow_raw_css: bool = False


class DesignSystemPack(DesignSystemBaseModel):
    id: str
    name: str
    version: str
    source: DesignSystemSource = Field(default_factory=DesignSystemSource)
    manifest: DesignSystemManifest
    tokens: dict[str, DesignToken] = Field(default_factory=dict)
    token_collections: dict[str, dict[str, Any]] = Field(default_factory=dict)
    themes: dict[str, ThemeDefinition] = Field(default_factory=dict)
    components: dict[str, ComponentContract] = Field(default_factory=dict)
    layouts: dict[str, LayoutRecipe] = Field(default_factory=dict)
    artifact_recipes: dict[str, ArtifactRecipe] = Field(default_factory=dict)
    code_connect: dict[str, dict[str, Any]] = Field(default_factory=dict)
    figma: dict[str, Any] | None = None
    constraints: DesignSystemConstraints = Field(default_factory=DesignSystemConstraints)


class ResolvedDesignSystem(DesignSystemBaseModel):
    selection: DesignSystemSelection
    pack_id: str
    pack_version: str
    tokens: dict[str, DesignToken]
    css_variables: dict[str, str]
    warnings: list[str] = Field(default_factory=list)


class DesignSystemSummary(DesignSystemBaseModel):
    pack_id: str
    version: str
    themes: list[str]
    modes: list[str]
    densities: list[str]
    allowed_nodes: list[str]
    components: list[str]
    component_contracts: dict[str, dict[str, Any]] = Field(default_factory=dict)
    token_aliases: list[str]
    recipes: list[str]
