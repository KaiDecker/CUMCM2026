"""Load and resolve the shared TOML project configuration."""

from __future__ import annotations

from pathlib import Path
import tomllib
from typing import Any

from .paths import CONFIG_PATH, ROOT


def load_config(path: Path | None = None) -> dict[str, Any]:
    config_path = path or CONFIG_PATH
    with config_path.open("rb") as handle:
        return tomllib.load(handle)


def configured_path(config: dict[str, Any], key: str) -> Path:
    relative = Path(config["paths"][key])
    resolved = (ROOT / relative).resolve()
    if ROOT not in resolved.parents and resolved != ROOT:
        raise ValueError(f"Configured path escapes the repository: {relative}")
    return resolved
