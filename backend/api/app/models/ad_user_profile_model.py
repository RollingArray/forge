"""ad_user_profile_model.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Validated Active Directory user profile model.

Responsibilities:
-----------------
- Define the employee profile returned by the directory service.
- Normalize and validate directory response fields.
- Provide a typed profile representation for application services."""

from pydantic import BaseModel, ConfigDict, Field


class ADUserProfile(BaseModel):
    """Validated corporate employee profile returned by AD."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    user_id: str = Field(alias="userId", min_length=1)
    first_name: str = Field(alias="firstName", min_length=1)
    last_name: str = Field(alias="lastName", min_length=1)
    full_name: str = Field(alias="fullName", min_length=1)
    designation: str = Field(min_length=1)
    department: str = Field(min_length=1)
    email: str = Field(min_length=3)
    country: str = Field(min_length=1)
    company: str = Field(min_length=1)
    manager: str = Field(min_length=1)
