"""File: data_paths.py

Application Data Paths

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the canonical filesystem locations for FORGE application data.

Responsibilities:
-----------------
- Resolve the application data root from environment configuration.
- Provide stable paths for data models, favorites, and AI proposals.
- Keep persistent storage locations independent of source package depth.
- Avoid creating directories as an import-time side effect.
"""

from __future__ import annotations

import os
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DATA_ROOT = API_ROOT / "data"

_configured_data_root = os.environ.get("FORGE_DATA_DIR", "").strip()

DATA_ROOT = (
    Path(_configured_data_root).expanduser().resolve()
    if _configured_data_root
    else _DEFAULT_DATA_ROOT.resolve()
)

DATA_MODEL_ROOT = DATA_ROOT / "data_model"
FAVORITES_ROOT = DATA_ROOT / "favorites"
AI_PROPOSALS_ROOT = DATA_ROOT / "ai_proposals"
