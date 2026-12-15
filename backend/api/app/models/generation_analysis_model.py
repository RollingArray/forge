"""generation_analysis_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility facade for generation analysis models.

Responsibilities:
-----------------
- Re-export generation analysis progress and status record models.
- Preserve the established module import path for existing callers.
- Delegate model definitions to their dedicated modules."""

from app.models.generation_analysis_progress_model import GenerationAnalysisProgress
from app.models.generation_analysis_status_record_model import GenerationAnalysisStatusRecord
