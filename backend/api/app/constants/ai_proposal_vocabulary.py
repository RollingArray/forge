"""ai_proposal_vocabulary.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Defines canonical vocabulary types and values for AI proposal workflows.

Responsibilities:
-----------------
- Define shared AI proposal mode and status types.
- Expose canonical values for CREATE and EDIT proposal modes.
- Expose canonical values for PROPOSE, CLARIFY, and UNSUPPORTED statuses.
- Keep proposal vocabulary consistent across request models, response models, and runtime services.
"""

from typing import Literal


ProposalMode = Literal["CREATE", "EDIT"]

ProposalStatus = Literal[
    "PROPOSE",
    "CLARIFY",
    "UNSUPPORTED",
]

PROPOSAL_CREATE_MODE = "CREATE"
PROPOSAL_EDIT_MODE = "EDIT"

PROPOSAL_STATUS_PROPOSE = "PROPOSE"
PROPOSAL_STATUS_CLARIFY = "CLARIFY"
PROPOSAL_STATUS_UNSUPPORTED = "UNSUPPORTED"

PROPOSAL_MODES = (
    PROPOSAL_CREATE_MODE,
    PROPOSAL_EDIT_MODE,
)

PROPOSAL_STATUSES = (
    PROPOSAL_STATUS_PROPOSE,
    PROPOSAL_STATUS_CLARIFY,
    PROPOSAL_STATUS_UNSUPPORTED,
)
