from __future__ import annotations

from typing import NoReturn


def render_section(*_: object, **__: object) -> NoReturn:
    raise RuntimeError("v0.3 renders ViewTree nodes, not fixed ArtifactSection branches.")
