from __future__ import annotations

from typing import Any


class BindError(ValueError):
    pass


def resolve_bind(root: Any, path: str | None) -> Any:
    if path is None:
        return None
    if hasattr(root, "model_dump"):
        current: Any = root.model_dump(mode="python", by_alias=True)
    else:
        current = root
    tokens = _tokens(path)
    for token in tokens:
        if isinstance(current, list):
            try:
                current = current[int(token)]
            except (ValueError, IndexError) as exc:
                raise BindError(f"Unresolved bind path: {path}") from exc
        elif isinstance(current, dict):
            if token not in current:
                raise BindError(f"Unresolved bind path: {path}")
            current = current[token]
        else:
            raise BindError(f"Unresolved bind path: {path}")
    return current


def _tokens(path: str) -> list[str]:
    if path == "/":
        return []
    if path.startswith("/"):
        return [part.replace("~1", "/").replace("~0", "~") for part in path.split("/")[1:]]
    return path.split(".")
