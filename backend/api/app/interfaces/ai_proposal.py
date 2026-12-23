"""
File: ai_proposal.py
Title: AI Proposal Domain Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the immutable domain representation of persisted AI proposals.

Responsibilities:
-----------------
- Represent AI proposal identity and ownership.
- Capture proposal type and structured payload.
- Associate proposals with their originating data model.
- Preserve proposal creation timestamps.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class AIProposal:
    """Represent an immutable generated AI proposal."""

    proposal_id: str
    owner_user_id: str
    proposal_type: str
    payload: dict[str, Any]
    created_at: datetime
    data_model_id: str | None = None
