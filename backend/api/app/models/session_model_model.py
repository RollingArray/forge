"""Session Model Model

Author:
-------
Ranjoy Sen

Purpose:
--------
API representation of a FORGE session.

Responsibilities:
-----------------
- Declare typed model fields: session_id, owner_user_id, name, status, created_at, updated_at.
- Provide a structured representation for the relevant FORGE API or service workflow."""

from datetime import datetime

from pydantic import BaseModel, Field

class SessionModel(BaseModel):
    """API representation of a FORGE session."""

    session_id: str
    owner_user_id: str
    name: str
    status: str
    created_at: datetime
    updated_at: datetime
