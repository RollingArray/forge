"""
FORGE Advanced Pattern Generation preview API.
"""

import hashlib
import random

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.authentication_dependency import get_authenticated_user
from app.models.pattern_preview_model import (
    PatternPreviewRequestModel,
    PatternPreviewResponseModel,
)
from app.services.generation.engine.pattern_engine import (
    PatternEngine,
    PatternSyntaxError,
)


router = APIRouter(
    prefix="/patterns",
    tags=["Patterns"],
    dependencies=[Depends(get_authenticated_user)],
)


@router.post(
    "/preview",
    response_model=PatternPreviewResponseModel,
)
def preview_pattern(
    request: PatternPreviewRequestModel,
) -> PatternPreviewResponseModel:
    """Generate reproducible sample values from an APG expression."""

    pattern = request.pattern

    if not pattern.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Pattern must contain at least one non-whitespace character.",
        )

    preview_values = []

    for index in range(request.sample_count):
        seed_material = f"{pattern}\0{index}".encode("utf-8")
        seed = int.from_bytes(
            hashlib.sha256(seed_material).digest()[:8],
            byteorder="big",
        )

        try:
            value = PatternEngine.generate(
                pattern=pattern,
                random_source=random.Random(seed),
            )
        except PatternSyntaxError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

        preview_values.append(value)

    return PatternPreviewResponseModel(
        valid=True,
        preview_values=preview_values,
    )
