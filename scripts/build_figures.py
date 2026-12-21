"""Build all registered scientific figures from structured result files."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.config import configured_path, load_config  # noqa: E402
from plotting import apply_publication_style  # noqa: E402
from plotting.a_input_audit import build_a_input_audit  # noqa: E402
from plotting.a_paper_figures import build_a_paper_figures  # noqa: E402
from plotting.a_solution import build_a_solution  # noqa: E402


FigureBuilder = Callable[[Path, Path], None]
FIGURE_BUILDERS: list[FigureBuilder] = []


def main() -> None:
    config = load_config()
    apply_publication_style(config)
    results = configured_path(config, "results")
    figures = configured_path(config, "figures")
    figures.mkdir(parents=True, exist_ok=True)

    builders = list(FIGURE_BUILDERS)
    if config["project"]["problem_id"] == "A":
        builders.append(build_a_input_audit)
        builders.append(build_a_solution)
        builders.append(build_a_paper_figures)
    for builder in builders:
        builder(results, figures)

    print(f"figure builders: {len(builders)}")
    print(f"figure directory: {figures.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
