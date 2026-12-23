"""
File: main.py
FORGE FastAPI Application

Author:
-------
Ranjoy Sen

Purpose:
--------
Initializes and configures the FORGE backend application.

Responsibilities:
-----------------
- Create the FastAPI application and configure middleware.
- Register application API routers.
- Recover persisted generation jobs during application startup.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router as api_router
from app.api.generation.dependencies import (
    generation_service,
    generation_analysis_coordinator,
)


app = FastAPI(
    title="FORGE API",
    version="0.1.0",
    description="Backend API for the FORGE synthetic data generation platform.",
)

@app.on_event("startup")
async def recover_generation_jobs() -> None:
    """Mark validated persisted RUNNING jobs as INTERRUPTED."""
    recovered = generation_service.recover_interrupted_jobs()
    if recovered:
        print(
            f"Generation startup recovery: marked {recovered} job(s) "
            "INTERRUPTED; no generation workers were started."
        )

    analysis_futures = generation_analysis_coordinator.recover_and_submit()
    if analysis_futures:
        print(
            f"Analysis startup recovery: resubmitted "
            f"{len(analysis_futures)} validation/quality run(s)."
        )

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health() -> dict[str, str]:
    """Return the current API health status."""

    return {"status": "ok"}
