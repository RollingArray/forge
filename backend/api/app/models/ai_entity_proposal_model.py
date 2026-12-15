"""Ai Entity Proposal Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility exports for ai_entity_proposal_model.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from __future__ import annotations

from app.models.ai_entity_proposal_request_model_model import AIEntityProposalRequestModel
from app.models.ai_entity_proposal_model_model import AIEntityProposalModel
