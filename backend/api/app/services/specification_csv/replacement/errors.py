"""
specification_csv_replacement_errors.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the CSV replacement conversion error.

Responsibilities:
-----------------
- Represent conversion failures with CSV location details.
- Expose section, row, and column information.
- Preserve ValueError compatibility.
"""

from __future__ import annotations

class _SpecificationCsvConversionError(ValueError):
    """A conversion failure with its originating CSV location."""

    def __init__(
        self,
        section: str,
        row: int | None,
        column: str | None,
        message: str,
    ) -> None:
        super().__init__(message)
        self.section = section
        self.row = row
        self.column = column
