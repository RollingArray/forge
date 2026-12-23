"""
File: user_search_result_model.py
Title: User Search Result Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the user information returned by FORGE user search.

Responsibilities:
-----------------
- Expose the user's identifier.
- Return the user's email address.
- Return the user's display name.
- Provide a structured response for user search consumers.
"""

from pydantic import BaseModel


class UserSearchResultModel(BaseModel):
    """Represent an existing FORGE user returned by user search."""

    user_id: str
    email: str
    display_name: str
