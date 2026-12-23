"""
File: specification_authoring_prompt.py
Title: Specification Authoring Prompt

Author:
-------
Ranjoy Sen

Purpose:
--------
Provide the canonical system prompt for specification authoring.

Responsibilities:
-----------------
- Assemble specification authoring prompt sections.
- Preserve the established public prompt constant.
- Maintain canonical prompt section ordering.
"""

from app.prompts.specification_authoring_policy import (
    SPECIFICATION_AUTHORING_POLICY,
)
from app.prompts.specification_authoring_fields import (
    SPECIFICATION_AUTHORING_FIELDS,
)
from app.prompts.specification_authoring_relationships import (
    SPECIFICATION_AUTHORING_RELATIONSHIPS,
)
from app.prompts.specification_authoring_contract import (
    SPECIFICATION_AUTHORING_CONTRACT,
)


SPECIFICATION_AUTHORING_SYSTEM_PROMPT = (
    SPECIFICATION_AUTHORING_POLICY
    + SPECIFICATION_AUTHORING_FIELDS
    + SPECIFICATION_AUTHORING_RELATIONSHIPS
    + SPECIFICATION_AUTHORING_CONTRACT
).strip()
