"""
File: population_mode_model.py
Title: FORGE Population Interface

Author:
-------
Ranjoy Sen

Purpose:
--------
Define a population domain contract shared across application services.

Responsibilities:
-----------------
- Define the supported population specification modes.
- Distinguish explicit population from automatic population.
- Provide stable enum values for population configuration.
"""

from enum import Enum


class PopulationMode(str, Enum):
    """How an entity population is specified."""

    EXPLICIT = "EXPLICIT"
    AUTO = "AUTO"
