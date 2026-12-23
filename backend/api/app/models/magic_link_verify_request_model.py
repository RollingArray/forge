"""
File: magic_link_verify_request_model.py
Title: Magic Link Verification Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the request contract for passwordless sign-in verification.

Responsibilities:
-----------------
- Carry the magic-link verification token.
- Enforce the configured minimum and maximum token lengths.
- Provide validated input to the authentication verification endpoint.
"""

from pydantic import BaseModel, Field


class MagicLinkVerifyRequestModel(BaseModel):
    token: str = Field(min_length=20, max_length=512)
