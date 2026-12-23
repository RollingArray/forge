"""
File: magic_link_request_response_model.py
Title: Magic Link Request Response Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the response returned when a passwordless sign-in link is requested.

Responsibilities:
-----------------
- Expose the message returned by the magic-link request workflow.
- Provide a structured response for authentication API consumers.
- Represent the response using a Pydantic model.
"""

from pydantic import BaseModel


class MagicLinkRequestResponseModel(BaseModel):
    message: str
