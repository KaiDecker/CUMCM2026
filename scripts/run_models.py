"""Run registered model pipelines and record provenance."""

from __future__ import annotations

from pathlib import Path
import random
import sys
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.config import load_config  # noqa: E402
from common.paths import ensure_output_directories  # noqa: E402
from common.results import write_run_manifest  # noqa: E402


ModelRunner = Callable[[], None]
MODEL_RUNNERS: list[ModelRunner] = []


def main() -> None:
    config = load_config()
    random.seed(config["reproducibility"]["random_seed"])
    ensure_output_directories()

    runners = list(MODEL_RUNNERS)
    if config["project"]["problem_id"] == "A":
        from models.a_drying import run_pipeline
        runners.append(run_pipeline)
    for runner in runners:
        runner()

    manifest = write_run_manifest()
    print(f"model runners: {len(runners)}")
    print(f"run manifest: {manifest.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
