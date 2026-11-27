"""Project configuration (TOML)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

try:  # Python 3.11+
    import tomllib as _toml
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as _toml


def _merge(base: dict, over: dict) -> dict:
    """Recursive merge: tables merged key by key, every other value (including arrays) replaced."""
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a TOML config and resolve relative paths against the config file's folder.

    Every key ending in ``_dir``, ``_file`` or ``_path`` (at any depth) is resolved.
    A top-level ``base_config_file`` names a config this one extends: the base is loaded first (its
    paths resolved against its own folder) and this file's entries are merged into it (tables key by
    key, other values replaced). Used for pre-specified sensitivity variants of a subject config.
    """
    path = Path(path).resolve()
    with open(path, "rb") as fh:
        cfg = _toml.load(fh)
    base = path.parent

    def _resolve(node: Any) -> Any:
        if isinstance(node, dict):
            out = {}
            for k, v in node.items():
                if isinstance(v, str) and v and k.endswith(("_dir", "_file", "_path")):
                    p = Path(v).expanduser()
                    out[k] = p if p.is_absolute() else (base / p).resolve()
                else:
                    out[k] = _resolve(v)
            return out
        if isinstance(node, list):
            return [_resolve(v) for v in node]
        return node

    cfg = _resolve(cfg)
    if "base_config_file" in cfg:
        b = Path(cfg.pop("base_config_file"))
        if b.resolve() == path:
            raise ValueError(f"{path}: base_config_file refers to itself")
        parent = load_config(b)
        parent.pop("_config_path", None)
        cfg = _merge(parent, cfg)
        cfg["_base_config_path"] = b.resolve()
    cfg["_config_path"] = path
    return cfg
