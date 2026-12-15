"""Create Session Request Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Request to create a FORGE session.

Responsibilities:
-----------------
- Declare typed model fields: name.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from pydantic import BaseModel, Field

class CreateSessionRequestModel(BaseModel):
    """Request to create a FORGE session."""

    name: str = Field(
        default="Untitled Session",
        min_length=1,
        max_length=120,
    )
