"""Build paper tables from structured result files."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.config import configured_path, load_config  # noqa: E402
from common.a_tables import build_a_tables  # noqa: E402
from common.a_supplement_report import build_a_supplement_report  # noqa: E402
from common.a_stopping_and_biot_report import build_a_stopping_and_biot_report  # noqa: E402


TableBuilder = Callable[[Path, Path], None]
TABLE_BUILDERS: list[TableBuilder] = []


def main() -> None:
    config = load_config()
    results = configured_path(config, "results")
    tables = configured_path(config, "tables")
    tables.mkdir(parents=True, exist_ok=True)

    builders = list(TABLE_BUILDERS)
    if config["project"]["problem_id"] == "A":
        builders.append(build_a_tables)
        builders.append(build_a_supplement_report)
        builders.append(build_a_stopping_and_biot_report)
    for builder in builders:
        builder(results, tables)

    print(f"table builders: {len(builders)}")
    print(f"table directory: {tables.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
