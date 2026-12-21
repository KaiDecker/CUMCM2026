"""Result provenance helpers."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from typing import Any

from .config import configured_path, load_config
from .paths import CONFIG_PATH, ROOT, ensure_output_directories


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git_revision() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()


def build_run_manifest(config: dict[str, Any] | None = None) -> dict[str, Any]:
    settings = config or load_config()
    return {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project": settings["project"],
        "random_seed": settings["reproducibility"]["random_seed"],
        "config_sha256": sha256_file(CONFIG_PATH),
        "git_revision": git_revision(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
    }


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def write_run_manifest() -> Path:
    ensure_output_directories()
    config = load_config()
    path = configured_path(config, "results") / "run_manifest.json"
    write_json(path, build_run_manifest(config))
    return path
