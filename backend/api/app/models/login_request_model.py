"""
File: login_request_model.py
Title: Login Request Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the request contract for FORGE authentication login.

Responsibilities:
-----------------
- Accept the email address supplied for authentication.
- Provide the request payload consumed by the login endpoint.
- Represent the login input as a Pydantic model.
"""

from pydantic import BaseModel


class LoginRequestModel(BaseModel):
    """HTTP request model for FORGE login."""

    email: str
