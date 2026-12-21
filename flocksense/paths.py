"""Filesystem locations, resolved relative to the repository root.

Resolving from this file (not the current working directory) means the code
behaves the same whether it is run from the repo root, ``tests/``, a notebook
or Streamlit Cloud.
"""

from pathlib import Path

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
CONFIG_FILE: Path = REPO_ROOT / "config.yaml"


def repo_path(relative: str | Path) -> Path:
    """Return ``relative`` as an absolute path inside the repository."""
    path = Path(relative)
    return path if path.is_absolute() else REPO_ROOT / path
