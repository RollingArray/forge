"""generation_quality_summary_response_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines compact quality metrics for the Results summary screen.

Responsibilities:
-----------------
- Identify the data model and generation job.
- Expose summarized population, relationship, and distribution metrics.
- Include statistical, throughput, and identity metrics."""

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from app.models.generation_quality_metric_summary_model import GenerationQualityMetricSummary


class GenerationQualitySummaryResponse(BaseModel):
    """Compact quality metrics for the Results summary screen."""

    data_model_id: str
    job_id: str
    population_fidelity: GenerationQualityMetricSummary
    relationship_count: GenerationQualityMetricSummary
    distribution_count: GenerationQualityMetricSummary
    statistical_count: GenerationQualityMetricSummary
    throughput: GenerationQualityMetricSummary
    identity_count: GenerationQualityMetricSummary
