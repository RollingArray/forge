"""
File: authentication_errors.py
Title: Authentication Errors

Author:
-------
Ranjoy Sen

Purpose:
--------
Define application exceptions for FORGE authentication failures.

Responsibilities:
-----------------
- Provide a common authentication exception type.
- Represent disallowed email-domain failures.
- Represent missing development-user configuration.
- Allow authentication failures to be handled consistently.
"""


class AuthenticationError(Exception):
    """Base error for FORGE authentication failures."""


class DomainNotAllowedError(AuthenticationError):
    """Raised when the user's email domain is not allowed."""


class DevelopmentUserNotConfiguredError(AuthenticationError):
    """Raised when a development user is not configured."""
