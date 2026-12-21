"""Repository paths resolved without machine-specific absolute paths."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config.toml"


def ensure_output_directories() -> None:
    """Create the standard generated-output directories."""
    for relative in (
        "data/processed",
        "outputs/results",
        "outputs/figures",
        "outputs/tables",
        "outputs/diagrams",
    ):
        (ROOT / relative).mkdir(parents=True, exist_ok=True)
