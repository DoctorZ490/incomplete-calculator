"""Three small helpers for incomplete.py: reading a typed number, and loading
and saving a calculation."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def parse_number(text: str | None, most: float) -> float | None:
    """A number from 0 to most, else None."""
    try:
        n = float((text or "").strip().rstrip("%"))
    except ValueError:
        return None
    if not 0 <= n <= most:  # also refuses "nan"
        return None
    return int(n) if n == int(n) else round(n, 2)


def load_plan(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_plan(path: Path, plan: dict) -> None:
    """Writes a new file, then swaps it in, so a crash can't leave half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1)
    os.replace(temp, path)
