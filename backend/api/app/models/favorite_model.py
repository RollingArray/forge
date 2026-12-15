"""Favorite Model

Author:
-------
Ranjoy Sen

Purpose:
--------
Compatibility exports for favorite_model.

Responsibilities:
-----------------
- Re-export model definitions from their dedicated modules.
- Preserve established import paths for existing FORGE application code.
- Keep model ownership and implementation in the dedicated model modules."""

from app.models.create_favorite_request_model_model import CreateFavoriteRequestModel
from app.models.favorite_response_model_model import FavoriteResponseModel
