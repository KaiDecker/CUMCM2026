"""Consistent multi-format figure export."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Any


def save_figure(
    figure: Any,
    stem: Path,
    formats: Iterable[str] = ("png", "pdf", "svg"),
    dpi: int = 300,
) -> list[Path]:
    stem.parent.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for suffix in formats:
        path = stem.with_suffix(f".{suffix}")
        figure.savefig(path, dpi=dpi if suffix == "png" else None, bbox_inches="tight")
        written.append(path)
    return written
