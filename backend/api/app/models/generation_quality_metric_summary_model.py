"""generation_quality_metric_summary_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines one compact quality metric for the Results summary.

Responsibilities:
-----------------
- Represent the metric value when available.
- Expose the measurement status.
- Provide a reusable metric structure for quality summaries."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class GenerationQualityMetricSummary(BaseModel):
    """One compact metric displayed in the Results quality summary."""

    value: float | int | None = None
    measurement_status: str
