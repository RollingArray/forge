"""
File: specification_authoring_contract.py
Title: Specification Generation Contract

Author:
-------
Ranjoy Sen

Purpose:
--------
Define the final specification generation contract.

Responsibilities:
-----------------
- Preserve complete user domain scope.
- Apply conservative technical defaults.
- Require internally consistent specifications.
- Defer acceptance to deterministic validation.
"""

SPECIFICATION_AUTHORING_CONTRACT = """SPECIFICATION GENERATION CONTRACT
- Produce one complete best-effort canonical specification from the supplied
  user input, refined description, and recorded clarifications.
- Preserve the user's domain scope, named concepts, requested entity families,
  and stated relationships. Represent the full requested model, not merely a
  minimal example.
- Infer conservative technical defaults where required to form the draft.
  Record material assumptions and uncertainties explicitly.
- Do not invent unsupported business facts, business rules, or constraints.
- Population count and scaling defaults are FORGE policy: use 100 and
  SCALABLE unless the user explicitly specifies otherwise.
- Where business semantics are uncertain, make the most defensible proposal
  supported by the input and record the assumption. Do not claim the inferred
  detail was supplied by the user.
- Keep entities, fields, identities, relationships, foreign keys, dependencies,
  constraints, and generation configurations internally consistent.
- Use only the canonical structure and supported FORGE values described above.
- The draft is a proposal, not a validation result. Deterministic FORGE
  validation remains authoritative for acceptance and generation readiness.
- Do not generate questions, decision items, or recommendations.

Return valid JSON only, with exactly:
message, specification, assumptions, reasoning."""
