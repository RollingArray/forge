"""Compatibility facade for population constraint analysis.

Author:
-------
Ranjoy Sen

Purpose:
--------
Preserve the original population constraint analysis import path.

Responsibilities:
-----------------
- Re-export structural population constraint analysis.
- Maintain compatibility with existing application consumers.
- Preserve the public analysis function.
"""

from .constraints.analysis import analyze_specification_constraints

__all__ = ["analyze_specification_constraints"]
