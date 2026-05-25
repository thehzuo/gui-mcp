from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DEFAULT_STUDIO_MODEL = "qwen2.5-coder:14b"


class RendererModelConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["auto", "stub", "ollama"] = "ollama"
    endpoint: str = Field(default="http://127.0.0.1:11434", max_length=300)
    model: str = Field(default=DEFAULT_STUDIO_MODEL, max_length=120)
    max_tokens: int = Field(default=6000, ge=256, le=16_000)
    temperature: float = Field(default=0.15, ge=0, le=2)
    context_window: int = Field(default=32_768, ge=2_048, le=262_144)
    request_timeout_seconds: int = Field(default=120, ge=1, le=600)
    retry_on_validation_error: int = Field(default=1, ge=0, le=2)

    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, value: str) -> str:
        if not value.startswith(("http://127.0.0.1", "http://localhost", "http://[::1]")):
            raise ValueError("Renderer model endpoint must be local.")
        return value.rstrip("/")
