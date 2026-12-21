"""Verify configured output artifacts and common numeric failure markers."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.config import configured_path, load_config  # noqa: E402


def contains_nonfinite(value: Any) -> bool:
    if isinstance(value, float):
        return value != value or value in (float("inf"), float("-inf"))
    if isinstance(value, dict):
        return any(contains_nonfinite(item) for item in value.values())
    if isinstance(value, list):
        return any(contains_nonfinite(item) for item in value)
    return False


def main() -> None:
    config = load_config()
    expected = config["expected_outputs"]
    failures: list[str] = []

    for category in ("results", "figures", "tables", "diagrams"):
        directory = configured_path(config, category)
        for filename in expected[category]:
            path = directory / filename
            if not path.is_file():
                failures.append(f"missing: {path.relative_to(ROOT)}")
                continue
            if config["validation"]["require_nonempty_artifacts"] and path.stat().st_size == 0:
                failures.append(f"empty: {path.relative_to(ROOT)}")
            if (
                category == "results"
                and config["validation"]["require_finite_results"]
                and path.suffix.lower() == ".json"
            ):
                payload = json.loads(path.read_text(encoding="utf-8"))
                if contains_nonfinite(payload):
                    failures.append(f"non-finite value: {path.relative_to(ROOT)}")

    if failures:
        raise SystemExit("\n".join(failures))
    print("configured outputs verified")


if __name__ == "__main__":
    main()
