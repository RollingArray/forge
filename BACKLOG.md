<!--
BACKLOG.md

Author:
-------
Ranjoy Sen

Purpose:
--------
Maintains the authoritative engineering backlog and ordered release plan for FORGE.

Responsibilities:
------------------
- Record engineering findings, risks, decisions, and test gaps.
- Track implementation status and acceptance criteria.
- Maintain release priorities and execution guidance.
-->

# FORGE Engineering Backlog

This file is the authoritative engineering register for FORGE audit findings,
corrective work, capability development, and end-to-end acceptance.

Status labels:
- [confirmed] Evidence establishes an implementation defect or gap.
- [risk] A plausible reliability or architectural risk requiring a decision or mitigation.
- [test-gap] Required test coverage is missing.
- [decision] Product or specification decision is required.
- [pending] Agreed work that has not yet been implemented or accepted.
- [done] Implemented and verified to the stated acceptance level.
- [active] Currently being implemented; only one work package may be active.
- [agreed] Product or engineering policy explicitly accepted but not yet implemented.

Audit and source-inspection findings do not constitute UI acceptance.
Do not mark an item done based only on source inspection.

---


## Release objective and ordered execution plan

**Destination: FORGE Release Candidate 1.0**

Deliver a stable, specification-driven synthetic data generation platform
whose supported end-to-end workflows are correct, reliable, demonstrable
through the FORGE UI, and ready for controlled release.

### Execution rules

1. Work on exactly one work package at a time.
2. Do not start the next work package until the current package is complete
   and its acceptance criteria have passed.
3. Mark a work package [active] only when work actually begins.
4. Mark individual findings [done] only after implementation, relevant
   automated tests, and the required acceptance evidence are complete.
5. Source inspection and automated tests support acceptance; they do not
   replace the required FORGE UI verification.
6. Preserve existing working-tree changes. Do not overwrite unrelated work.
7. Do not commit or push without explicit approval.
8. If a blocker is discovered, record it and resolve or explicitly agree
   its disposition before proceeding.
9. Do not introduce new capabilities merely to make the specification fit
   the implementation. Agree product and specification decisions first.

Only one work package may be [active] at any time.

### Ordered release work packages

#### WP-01: Specification integrity
Priority: P0
Status: [done]

Scope:
- SPEC-01: Canonical specification validation before generation.
- SPEC-02: Whole-candidate validation before field persistence.
- TEST-09: Specification preflight and candidate validation tests.

Exit criteria:
- [done] Invalid specifications cannot create generation jobs or artifacts.
- [done] Warning-only specifications remain eligible for generation.
- [done] Invalid field changes cannot corrupt an existing valid specification.
- [done] API/service regression tests pass.
- [done] The behavior is verified through the FORGE UI.

Completion evidence:
- Canonical generation preflight and whole-candidate validation are covered
  by the existing specification validation and preflight regression tests.
- Unsupported field types now produce explicit validation errors.
- Constraint diagnostics identify the specific invalid entity, field,
  operator, comparison value or numeric value.
- 73 related regression tests passed.
- Both additional validation fixes were verified through the FORGE UI.

#### WP-02: Generated data correctness
Priority: P0
Status: [active]

Scope:
- SEM-01 and SEM-02: Semantic UNIQUE validation and semantic-store integrity.
- POP-01: Correct identity capacity for independent foreign-key dimensions.
- NUM-01: Optional DECIMAL precision and scale authoring, validation and
  generation.
- NUM-02, NUM-03 and NUM-05: Exact decimal representation and numeric
  boundary preservation across supported workflows.
- TEST-01 through TEST-04.

Exit criteria:
- [done] Semantic UNIQUE values remain unique across the complete dataset.
- [done] Corrupt semantic state cannot silently cause duplicate generation.
- [done] Population capacity agrees with generation identity construction.
- [done] Supported decimal values and bounds retain their intended precision.
- [done] Focused exact-decimal backend and frontend regression tests pass.
- [done] Remaining semantic and identity-capacity backend regression tests pass.
- [pending] Supported behavior is verified through the FORGE UI.

Completion evidence:
- Population allocation solver implementation and regression verification
  completed. See Section 6, Population allocation (WP-02).
- WP02-POP-002 frontend implementation completed. Allocation status and
  diagnostics are exposed, and the candidate decision UI distinguishes
  FEASIBLE, INFEASIBLE and UNRESOLVED outcomes.
- SEM-01: Semantic UNIQUE evaluation errors now fail overall validation
  rather than allowing a fail-open result. Commit `c98810e`.
- SEM-02: Missing UNIQUE semantic state is reconstructed from committed
  artifacts only after validating completeness and uniqueness. Invalid
  artifacts and corrupt existing semantic state fail closed. Commit
  `6ad7c32`.
- 14 validator tests passed for SEM-01; 103 generation service tests
  passed for SEM-02, including six real-artifact resume scenarios.
- 78 focused population and generation regression tests passed,
  including finite local identity candidate-capacity rejection.
- Exact DECIMAL implementation completed across the covered backend and
  frontend paths.
- NUM-01: Optional DECIMAL precision and scale implemented across backend
  validation, exact scaled-integer generation, and frontend field authoring.
  Supports UNIFORM and NORMAL distributions while preserving legacy
  behavior when precision and scale are omitted.
- NUM-01 frontend supports precision/scale validation, editing, AI proposal
  restoration, serialization and reset behavior.
- 172 focused backend regression tests passed for decimal precision,
  field-generation validation and generation services.
- Full backend API suite: 386 tests passed.
- Angular production build passed. Frontend unit tests: 8 passed and 1
  failed in the app scaffold title assertion (`app.spec.ts`); its status
  before this change has not been established.
- NUM-01 FORGE UI acceptance remains outstanding.
- 168 focused backend pytest tests passed, covering decimal import,
  validation, conversion, planning, persistence, checkpoint hashing and
  exact constraint comparison.
- 7 exact-decimal frontend utility tests passed.
- Angular production build completed successfully.
- Playwright acceptance remains outstanding for decimal field authoring,
  constraint authoring, persistence, generation and CSV output.
- SEM-01 and SEM-02 implementation and regression verification completed.
  Remaining identity-capacity diagnostic acceptance is tracked under POP-01.
- TEST-01 through TEST-04 require review and completion.

#### WP-03: Execution, artifacts and recovery
Priority: P0

Scope:
- ART-01 through ART-06: Atomic artifact writes, reconciliation and recovery.
- REC-01: Random generation state and resume determinism.
- SEM-04 and SEM-05: Semantic-store concurrency and recovery robustness.
- TEST-05 and TEST-06.

Exit criteria:
- Interrupted writes cannot expose incomplete final artifacts as valid.
- Checkpoint, progress and artifact row counts reconcile.
- Interrupted generation resumes safely.
- Recovery behavior is deterministic where the specification and seed
  require deterministic equivalence.
- Failure scenarios are covered by automated tests.
- Recovery is demonstrated through the FORGE UI.

#### WP-04: Validation and quality confidence
Priority: P0

Scope:
- GEN-VAL-01: Independent generation and validation outcomes.
- SPEC-03: NOT_EVALUATED reporting semantics.
- QLT-01 through QLT-11: Quality measurement correctness and resilience.
- TEST-10 through TEST-13.

Exit criteria:
- Generation execution status is not incorrectly downgraded by a
  post-generation validation or quality-analysis exception.
- Validation conformance remains independently visible.
- Unsupported or unevaluated rules are never represented as passed.
- Invalid, missing, unavailable and measured-zero quality values are
  distinguishable.
- Quality reporting and frontend/backend calculations agree.
- Automated regression tests pass.
- Results and validation behavior are verified through the FORGE UI.

#### WP-05: Activity and product reliability
Priority: P1

Scope:
- ACT-01 through ACT-06.
- TEST-07, TEST-08 and TEST-14.
- Resolve outstanding activity product decisions where necessary.

Exit criteria:
- Activity persistence and index recovery are reliable.
- Activity access and presentation remain appropriately scoped.
- Supported activity events are recorded consistently.
- Unknown presentation values do not break the activity feed.
- Relevant tests pass and behavior is verified through the FORGE UI.

#### WP-06: Model Studio E2E test implementation
Priority: P0
Status: [active]

Objective:
- Implement and execute the finalized FORGE Model Studio E2E Test Catalogue.
- Complete all 31 suites, MS01–MS31, one suite at a time.
- Use Aerospace Enterprise Model v2 as the primary integrated test model.

Execution standards:
- Playwright for frontend end-to-end tests.
- Pytest for backend regression tests.
- Angular production build for frontend build validation.
- Do not add Angular unit or component tests.
- Agree the test architecture, fixtures, setup and cleanup strategy before implementation.
- Preserve the approved suite IDs, case IDs, scenarios and expected outcomes.
- Update each case from [pending] to [active] when work begins and [done] only after execution and required evidence pass.
- Record relevant test evidence and commit references as work is completed.

Suite and test-case tracking:

##### MS01: Model Studio entry and navigation
Status: [done]
Objective: Verify that a user can enter Model Studio and navigate the model authoring experience.
- [done] **MS01-01**: Open Model Studio for a valid data model. Expected result: Model Studio loads successfully.
- [done] **MS01-02**: Load an existing specification. Expected result: Entities and relationships appear.
- [done] **MS01-03**: Open a model with no entities. Expected result: Empty state is displayed correctly.
- [done] **MS01-04**: Navigate between Model Studio and validation. Expected result: Navigation retains the correct data model context.
- [done] **MS01-05**: Open an invalid or unavailable model. Expected result: Appropriate error state is displayed.
- [done] **MS01-06**: Reload Model Studio. Expected result: Specification is loaded again from persisted state.

Evidence:
- All six MS01 Playwright E2E cases passed.
- Full local Playwright regression: 59 passed, 0 failed.
- Angular production build passed.

##### MS02: Entity creation
Status: [done]
Objective: Verify entity creation, configuration, validation and persistence.
- [done] **MS02-01**: Open the create-entity dialog. Expected result: Dialog opens with the required controls.
- [done] **MS02-02**: Create entity with valid name and description. Expected result: Entity is created with default population settings.
- [done] **MS02-03**: Create entity with custom population settings. Expected result: Configured population and scaling are persisted.
- [done] **MS02-04**: Prevent entity creation when required name is missing. Expected result: Save is blocked.
- [done] **MS02-05**: Reject duplicate entity name. Expected result: Duplicate is rejected.
- [done] **MS02-06**: Cancel entity creation. Expected result: No entity is persisted.
- [done] **MS02-07**: Verify entity persistence after reload. Expected result: Entity details remain available after reload.

Evidence:
- All seven MS02 Playwright E2E cases passed.
- Complete MS02 run: 8 passed, 0 failed, including local authentication setup.
- Verified HTTP 201 creation responses, default and custom population configuration, validation, duplicate rejection, cancellation and persistence after reload.
- Commit: fe19966 (test(e2e): complete Model Studio entity creation coverage).

##### MS03: Entity editing
Status: [done]
Objective: Verify modification of an existing entity.
- [done] **MS03-01**: Open an existing entity for editing. Expected result: Existing values populate the dialog.
- [done] **MS03-02**: Update entity description. Expected result: Updated description is persisted.
- [done] **MS03-03**: Update population. Expected result: Updated population is persisted.
- [done] **MS03-04**: Attempt invalid entity update. Expected result: Validation prevents invalid save.
- [done] **MS03-05**: Cancel editing. Expected result: Original values remain unchanged.
- [done] **MS03-06**: Reload after editing. Expected result: Updated entity values are displayed.

Evidence:
- All six MS03 Playwright E2E cases passed.
- Complete MS03 run: 7 passed, 0 failed, including local authentication setup.
- Verified existing entity values, description and population updates, invalid population validation, cancellation without an update request, and persistence after browser reload.

##### MS04: Entity deletion
Status: [done]
Objective: Verify safe entity deletion and dependency handling.
- [done] **MS04-01**: Request entity deletion. Expected result: Confirmation is displayed.
- [done] **MS04-02**: Cancel deletion. Expected result: Entity remains.
- [done] **MS04-03**: Confirm deletion of an eligible entity. Expected result: Entity is deleted.
- [done] **MS04-04**: Attempt deletion with dependent fields or model structures. Expected result: Dependency rules are enforced.
- [done] **MS04-05**: Simulate deletion API failure. Expected result: Error is displayed and state is retained.
- [done] **MS04-06**: Retry deletion after failure. Expected result: Deletion can complete successfully.

Evidence:
- All six MS04 Playwright E2E cases passed.
- Complete MS04 run: 7 passed, 0 failed, including local authentication setup.
- Verified deletion confirmation, cancellation without deletion, successful HTTP 204 deletion, HTTP 409 dependency protection, HTTP 500 failure handling with retained state, and successful retry after failure.
- No application code changes were required.

##### MS05: Field creation
Status: [done]
Objective: Verify adding fields to an entity.
- [done] **MS05-01**: Open field creation dialog. Expected result: Dialog opens in create mode.
- [done] **MS05-02**: Create a valid field. Expected result: Field is created.
- [done] **MS05-03**: Create field with empty name. Expected result: Save is blocked.
- [done] **MS05-04**: Create duplicate field name. Expected result: Duplicate is rejected.
- [done] **MS05-05**: Cancel field creation. Expected result: No field is persisted.
- [done] **MS05-06**: Reload after creation. Expected result: Field appears in the entity.
Evidence: Playwright `--grep "MS05"`: 7 passed, including local authentication. Angular production build: passed.

##### MS06: Field editing
Status: [done]
Objective: Verify field modification while preserving existing configuration.
- [done] **MS06-01**: Open existing field. Expected result: Existing configuration is populated.
- [done] **MS06-02**: Edit permitted field properties. Expected result: Changes are saved.
- [done] **MS06-03**: Verify locked configuration options. Expected result: Restricted options cannot be changed.
- [done] **MS06-04**: Cancel field editing. Expected result: Original configuration remains.
- [done] **MS06-05**: Reload after editing. Expected result: Saved field configuration is retained.
Evidence: Playwright `--grep "MS06"`: 6 passed, including local authentication. Full Playwright regression: 89 passed.

##### MS07: Field deletion
Status: [done]
Objective: Verify safe field deletion.
- [done] **MS07-01**: Request field deletion. Expected result: Confirmation is displayed.
- [done] **MS07-02**: Cancel deletion. Expected result: Field remains.
- [done] **MS07-03**: Delete field without dependencies. Expected result: Field is removed.
- [done] **MS07-04**: Delete field used by identity. Expected result: Deletion is blocked.
- [done] **MS07-05**: Delete field used by FK, relationship or constraint. Expected result: Dependency rules are enforced.
- [done] **MS07-06**: Simulate deletion failure and retry. Expected result: Error is displayed and retry works.
Evidence: Playwright `--grep "MS07"`: 7 passed, including local authentication. Full Playwright regression: 95 passed. Angular production build: passed with compiler and bundle-budget warnings. E2E dependency coverage: identity and foreign key.

##### MS08: Field type and generation configuration
Status: [active]
Objective: Verify all supported field types and their configuration options.
Scope note: Date-aware generation, including calendar validation, timezone handling and date-boundary enforcement, is outside the current Advanced Pattern Generation scope. Date-shaped patterns currently validate and generate string components only. MS08-29 to MS08-35 remain pending for a future date-generation capability.
- [done] **MS08-01**: Create IDENTIFIER field. Expected result: Sequential identity values.
- [done] **MS08-02**: Create STRING with RANDOM_STRING. Expected result: Values respect configured length.
- [done] **MS08-03**: RANDOM_STRING with ALPHA. Expected result: Alphabetic characters only.
- [done] **MS08-04**: RANDOM_STRING with DIGITS. Expected result: Numeric characters only.
- [done] **MS08-05**: RANDOM_STRING with ALPHANUMERIC. Expected result: Only permitted characters.
- [done] **MS08-06**: Configure minimum and maximum string length. Expected result: Generated lengths stay within range.
- [done] **MS08-07**: Configure STRING with PATTERN. Expected result: Generated values follow pattern tokens.
- [done] **MS08-08**: Pattern containing literal characters. Expected result: Literal characters are preserved.
- [done] **MS08-09**: Configure STRING with SEMANTIC / UNIQUE. Expected result: Each requested row receives its corresponding unique semantic value.
- [done] **MS08-10**: Configure STRING with SEMANTIC / VOCABULARY. Expected result: Generated values come from the persisted semantic vocabulary.
- [done] **MS08-11**: Configure INTEGER with UNIFORM. Expected result: Whole-number values remain within bounds.
- [done] **MS08-12**: Configure INTEGER with DISCRETE_UNIFORM. Expected result: Whole-number values remain within bounds.
- [done] **MS08-13**: Configure DECIMAL with UNIFORM. Expected result: Decimal values remain within bounds.
- [done] **MS08-14**: Configure DECIMAL with NORMAL. Expected result: Bounded normal values are produced.
- [done] **MS08-15**: Configure DECIMAL with precision and scale. Expected result: Values respect configured decimal grid.
- [done] **MS08-16**: Configure DECIMAL without precision and scale. Expected result: Valid bounded decimal values are produced.
- [done] **MS08-17**: Configure BOOLEAN. Expected result: Valid boolean values are produced.
- [done] **MS08-18**: Configure CATEGORICAL. Expected result: Values belong to the configured set.
- [done] **MS08-19**: Save and reload each field type. Expected result: Configuration remains intact.
- [done] **MS08-20**: Enter invalid configuration parameters. Expected result: UI prevents invalid save.
- [done] **MS08-21**: Submit unsupported generation configuration through API. Expected result: Backend rejects unsupported configuration.
- [done] **MS08-22**: Preserve legacy pattern tokens. Expected result: `#`, `A`, `a`, and `X` retain their existing generation behaviour.
- [done] **MS08-23**: Generate numeric ranges. Expected result: Inclusive numeric ranges generate only permitted values.
- [done] **MS08-24**: Generate fixed-width numeric ranges. Expected result: Leading zeros and configured output width are preserved.
- [done] **MS08-25**: Generate character ranges. Expected result: Uppercase and lowercase character ranges generate valid characters, including their boundaries.
- [done] **MS08-26**: Generate alternatives. Expected result: Expressions such as `(IN|US|UK)` produce only configured alternatives.
- [done] **MS08-27**: Generate repeated expressions. Expected result: Repetition produces the requested number of valid characters or expressions.
- [done] **MS08-28**: Generate composite patterns. Expected result: Literals, legacy tokens, ranges, alternatives and repetitions combine correctly.
- [pending] **MS08-29**: Generate standard numeric date formats. Expected result: ISO, year-month, month-day-year, day-month-year, compact and short-year formats are generated correctly.
- [pending] **MS08-30**: Generate textual date formats. Expected result: Abbreviated and full month names, with correct casing and separators, are generated correctly.
- [pending] **MS08-31**: Generate date component formats. Expected result: Four-digit and two-digit years, padded and unpadded months and days, month-only and year-only formats work correctly.
- [pending] **MS08-32**: Generate date-time formats. Expected result: ISO date-time, 12-hour and 24-hour time, minutes, seconds and AM/PM formats work correctly.
- [pending] **MS08-33**: Generate timezone-aware date-time values. Expected result: UTC and explicitly configured timezone offsets are represented correctly.
- [pending] **MS08-34**: Generate dates within configured boundaries. Expected result: Generated dates remain within inclusive start and end dates.
- [pending] **MS08-35**: Validate calendar correctness. Expected result: Month lengths, leap years, leap days and year boundaries never produce impossible dates.
- [done] **MS08-36**: Validate malformed and unsupported advanced patterns. Expected result: Invalid expressions, ranges, repetitions, alternatives and delimiters are rejected with actionable diagnostics.
- [done] **MS08-37**: Verify generated dataset conformance to advanced patterns. Expected result: Every generated value conforms to its configured expression, including literals, tokens, ranges, alternatives and repetitions, and applicable field constraints.
- [done] **MS08-38**: Verify advanced pattern persistence. Expected result: Pattern definitions survive specification save, reload and subsequent generation without modification.


Evidence:
- Playwright test discovery: 21 independent MS08 test declarations confirmed.
- TypeScript check: passed with no errors.
- Targeted MS08 Playwright execution: 22 passed, including isolated authentication setup. All 21 acceptance cases passed individually.
- Full isolated Playwright regression: 120 passed, 0 failed, including real-email magic-link verification and Workspace navigation. Execution time: 5.1 minutes.
- MS08-10 vocabulary verification: passed. The test reads the candidate runtime's persisted semantic.json for the exact model and job, verifies 50 non-empty VOCABULARY entries, and confirms every generated PRODUCT_CATEGORY value belongs to that vocabulary. Generation telemetry independently confirms vocabulary generation activity.
- Angular production build: previously passed with existing unused-import and bundle/style budget warnings. No application code was changed in this test refactor.
- Backend APG regression: 173 passed, 4 dependency deprecation warnings. Coverage includes pattern parsing, generation, preview API and CSV lifecycle.

##### MS09: Entity identity and primary keys
Status: [done]
Objective: Verify entity identity display, selection, persistence, cancellation and validation.

- [done] **MS09-01**: Open the identity dialog. Expected result: Existing entity identity is displayed and the current identity field is selected.
- [done] **MS09-02**: Select another identity field and cancel. Expected result: The original identity remains unchanged.
- [done] **MS09-03**: Save an updated identity. Expected result: The updated identity is persisted through the API and specification, survives page reload, and is displayed in the inspector.
- [done] **MS09-04**: Attempt to save an empty identity. Expected result: Save is blocked and the original identity remains unchanged.

Backend Regression Coverage:
- Identity update service persists valid identity changes and does not rewrite unchanged identity definitions.
- Unknown identity fields are rejected without persisting invalid changes.
- API request validation rejects empty and duplicate identity fields.
- IDENTIFIER fields require the SEQUENTIAL_ID generation strategy.
- Valid sequential identity configuration is accepted.
- Generated identity values are unique and non-null/non-blank, including across chunked generation.
- Generation integrity validation detects duplicate identities, missing identity fields, and null or blank identity components.

Verification Evidence:
- Backend generation validator and entity generator regression: 78 passed.
- Backend specification, API and field-generation validation: 62 passed.
- Playwright E2E: 4/4 MS09 scenarios passed. The run reported 5 total tests, including local authentication setup.
- Playwright coverage includes existing identity display, field selection and cancellation, identity update and persistence, page reload, and empty-selection prevention.
- No production application code was modified. Changes are limited to backlog documentation and regression tests.

##### MS10: Composite identity keys
Status: [done]
Objective: Verify composite identity selection, persistence, ordering, editing and cancellation.

- [done] **MS10-01**: Open an entity with an existing composite identity. Expected result: All identity components are selected and displayed in their persisted order.
- [done] **MS10-02**: Select multiple identity fields. Expected result: Multiple fields can be selected and their selection order is preserved.
- [done] **MS10-03**: Save a new composite identity. Expected result: All selected components are persisted in the specified order.
- [done] **MS10-04**: Edit an existing composite identity. Expected result: Updated identity components are persisted in the specified order.
- [done] **MS10-05**: Cancel a composite identity edit. Expected result: The original composite identity remains unchanged.
- [done] **MS10-06**: Reload a specification containing a composite identity. Expected result: All identity components and their ordering are preserved.

Backend Regression Coverage:
- Composite identity updates persist the complete ordered field list.
- Duplicate identity components are rejected by request validation.
- Unknown identity fields are rejected without persisting invalid changes.
- Composite identity generation produces unique combined identity tuples.
- Chunked composite identity allocation produces the same results as full allocation.
- Generation validation detects duplicate composite identity tuples, including cases where individual components are not independently unique.

Verification Evidence:
- Backend specification, generation validator and entity generator regression: 92 passed.
- Playwright E2E: 6/6 MS10 scenarios passed. The run reported 7 total tests, including local authentication setup.
- TypeScript compilation: passed.
- No production application code was modified. Changes are limited to test fixtures, E2E tests, backend regression tests and backlog documentation.
##### MS11: Foreign keys
Status: [done]
Objective: Verify single-field FK creation and integrity.
- [done] **MS11-01**: Open FK dialog. Expected result: Dialog opens.
- [done] **MS11-02**: Select source entity. Expected result: Source is correctly identified.
- [done] **MS11-03**: Select target entity. Expected result: Target is correctly identified.
- [done] **MS11-04**: Attempt same source and target. Expected result: Invalid self-reference is prevented.
- [done] **MS11-05**: Select target without identity. Expected result: FK cannot be saved.
- [done] **MS11-06**: Resolve matching source and target fields. Expected result: Mapping is derived correctly.
- [done] **MS11-07**: Source field missing. Expected result: Save is blocked.
- [done] **MS11-08**: Create valid FK. Expected result: FK is persisted.
- [done] **MS11-09**: Attempt duplicate FK. Expected result: Duplicate is rejected.
- [done] **MS11-10**: Edit FK. Expected result: Mapping remains valid.
- [done] **MS11-11**: Cancel FK edit. Expected result: Original FK remains.
- [done] **MS11-12**: Delete FK with no relationship dependency. Expected result: FK is deleted.
- [done] **MS11-13**: Delete FK with dependent relationship. Expected result: Deletion is blocked.
- [done] **MS11-14**: Reload specification. Expected result: FK remains persisted.

##### MS12: Composite foreign keys
Status: [done]
Objective: Verify FK mappings derived from composite target identity.
- [done] **MS12-01**: Open FK dialog. Expected result: Source and target entities are available.
- [done] **MS12-02**: Attempt same source and target. Expected result: Invalid endpoint combination is prevented.
- [done] **MS12-03**: Open from entity context. Expected result: Source is preselected.
- [done] **MS12-04**: Verify source and target identity requirements. Expected result: FK requires valid target identity.
- [done] **MS12-05**: Select target without identity. Expected result: Save is blocked.
- [done] **MS12-06**: Create single-field mapping. Expected result: Mapping is derived automatically.
- [done] **MS12-07**: Create composite mapping. Expected result: All target identity components are mapped.
- [done] **MS12-08**: Source fields missing. Expected result: FK cannot be saved.
- [done] **MS12-09**: Change target entity. Expected result: Mapping is recalculated.
- [done] **MS12-10**: Attempt duplicate FK. Expected result: Duplicate is rejected.
- [done] **MS12-11**: Save valid FK. Expected result: FK is persisted.
- [done] **MS12-12**: Edit existing FK. Expected result: Endpoints remain locked.
- [done] **MS12-13**: Cancel edit. Expected result: Original mapping is preserved.
- [done] **MS12-14**: Request deletion and cancel. Expected result: FK remains.
- [done] **MS12-15**: Delete FK used by relationship. Expected result: Deletion is blocked.
- [done] **MS12-16**: Delete FK after removing dependency. Expected result: FK is deleted.
- [done] **MS12-17**: Simulate deletion failure and retry. Expected result: Error and retry behavior work.

Backend Regression Coverage:
- Composite foreign key creation persists the complete source-to-target identity mapping.
- Target identity ordering is preserved when constructing composite mappings.
- Missing source fields, incomplete mappings, field-count mismatches and duplicate mappings are rejected.
- Composite foreign key updates persist valid mappings and reject incomplete mappings.
- Existing single-field foreign key regression coverage remains intact.

Verification Evidence:
- Backend specification regression: 185 passed.
- Playwright MS11: 14/14 scenarios passed.
- Playwright MS12: 17/17 scenarios passed.
- Complete foreign-key E2E test file: 32/32 passed, including local authentication setup.
- Previously combined MS09-MS12 Playwright regression: 42/42 passed.
- After the specification-response synchronization change, all three previously failing interception tests passed; targeted run: 4/4 including authentication setup.
- No production application code was modified. Changes are limited to test fixtures, E2E tests, backend regression tests and backlog documentation.

##### MS13: Relationships
Status: [done]
Objective: Verify that relationships resolve through existing compatible foreign keys.
- [done] **MS13-01**: Open relationship dialog. Expected result: Entity endpoints are available.
- [done] **MS13-02**: Attempt same source and target. Expected result: Invalid endpoints are prevented.
- [done] **MS13-03**: Open from entity context. Expected result: Source is preselected.
- [done] **MS13-04**: Select valid endpoints. Expected result: Endpoints are accepted.
- [done] **MS13-05**: Select endpoints without compatible FK. Expected result: User is prompted to define FK first.
- [done] **MS13-06**: Resolve existing FK mapping. Expected result: Correct field mapping is displayed.
- [done] **MS13-07**: Multiple FKs between endpoints. Expected result: Ambiguity warning is displayed.
- [done] **MS13-08**: Verify relationship options after FK resolution. Expected result: Options become available only after resolution.
- [done] **MS13-09**: Select ONE_TO_ONE. Expected result: Type is saved correctly.
- [done] **MS13-10**: Select ONE_TO_MANY. Expected result: Type is saved correctly.
- [done] **MS13-11**: Select MANY_TO_ONE. Expected result: Type is saved correctly.
- [done] **MS13-12**: Select MANY_TO_MANY. Expected result: Type is saved correctly.
- [done] **MS13-13**: Set source participation. Expected result: Source participation is saved.
- [done] **MS13-14**: Set target participation. Expected result: Target participation is saved.
- [done] **MS13-15**: Test MANDATORY / MANDATORY. Expected result: Both endpoints require participation.
- [done] **MS13-16**: Test MANDATORY / OPTIONAL. Expected result: Source is mandatory, target optional.
- [done] **MS13-17**: Test OPTIONAL / MANDATORY. Expected result: Source is optional, target mandatory.
- [done] **MS13-18**: Test OPTIONAL / OPTIONAL. Expected result: Both endpoints are optional.
- [done] **MS13-19**: Edit relationship. Expected result: Endpoints remain locked; type and participation can be updated.
- [done] **MS13-20**: Cancel or confirm deletion. Expected result: Cancellation preserves relationship; confirmation deletes it.
Validation evidence:
- Backend specification regression: 296 passed.
- Targeted MS13 Playwright regression: 20/20 scenarios passed (21/21 including local authentication setup).
- Combined MS11-MS13 Playwright regression: 52/52 passed, including local authentication setup.
- Angular production build: successful. Existing Angular unused-import and bundle/CSS budget warnings remain.
- No production application code was modified.

##### MS14: Relationship constraints
Status: [done]
Objective: Verify relationship-level restrictions and consistency.

- [done] **MS14-01**: Create relationship with valid FK and verify acceptance. Expected result: Relationship is accepted.
- [done] **MS14-02**: Reject relationship with incompatible FK field types. Expected result: Incompatible field mappings are rejected.
- [done] **MS14-03**: Edit source participation and enforce the updated rule during generation. Expected result: Generated data follows the updated participation rule.
- [done] **MS14-04**: Delete relationship and release dependent foreign key. Expected result: The dependent foreign key can subsequently be removed.
- [done] **MS14-05**: Verify relationship cardinality against generated data. Expected result: Generated ONE_TO_ONE data satisfies cardinality and validation passes.
- [done] **MS14-06**: Verify mandatory source participation. Expected result: Infeasible population allocation is rejected when mandatory source participation cannot be satisfied.
- [done] **MS14-07**: Verify mandatory target participation. Expected result: Every Child has a valid Parent reference in generated data.
- [done] **MS14-08**: Verify optional source participation. Expected result: Parents without Children are accepted while mandatory Child-to-Parent references remain valid.

Validation evidence:
- MS14 Playwright E2E: 8/8 relationship constraint scenarios passed.
- Full execution: 9/9 passed, including local authentication setup.
- MS14-05 verified ONE_TO_ONE cardinality against generated Parent and Child artifacts and validation evidence.
- MS14-06 verified rejection of an infeasible population target of 23 against a minimum required population of 24.
- MS14-07 verified mandatory Child-to-Parent references, including null and dangling reference checks.
- MS14-08 verified that at least 12 Parents can have no Children while all Child references remain valid.
- Generated datasets, persisted relationship validation evidence and population allocation outcomes were verified through the Playwright E2E workflow.

##### MS15: Field constraints
Status: [complete]
Objective: Verify constraint authoring and generated-data validation.
- [complete] **MS15-01**: Open constraint dialog. Expected result: Dialog opens.
- [complete] **MS15-02**: Select target field. Expected result: Correct field is available.
- [complete] **MS15-03**: Select comparison operator. Expected result: Supported operator is accepted.
- [complete] **MS15-04**: Enter comparison value. Expected result: Value is accepted.
- [complete] **MS15-05**: Save valid constraint. Expected result: Constraint is persisted.
- [complete] **MS15-06**: Attempt missing field. Expected result: Save is blocked.
- [complete] **MS15-07**: Attempt unsupported operator. Expected result: Backend rejects it.
- [complete] **MS15-08**: Edit existing constraint. Expected result: Existing values populate.
- [complete] **MS15-09**: Verify operator remains locked during editing. Expected result: Original operator cannot be changed.
- [complete] **MS15-10**: Update comparison value. Expected result: Updated value is persisted.
- [complete] **MS15-11**: Cancel editing. Expected result: Original constraint remains.
- [complete] **MS15-12**: Delete constraint. Expected result: Constraint is removed.
- [complete] **MS15-13**: Validate > constraint. Expected result: Correct values pass; violations fail.
- [complete] **MS15-14**: Validate >= constraint. Expected result: Correct values pass; violations fail.
- [complete] **MS15-15**: Validate < constraint. Expected result: Correct values pass; violations fail.
- [complete] **MS15-16**: Validate <= constraint. Expected result: Correct values pass; violations fail.
- [complete] **MS15-17**: Validate == constraint. Expected result: Correct values pass; violations fail.
- [complete] **MS15-18**: Validate != constraint. Expected result: Correct values pass; violations fail.
- [complete] **MS15-19**: Verify constraint result in validation report. Expected result: Correct status and diagnostic are shown.
- [complete] **MS15-20**: Reload specification. Expected result: Constraint persists.
Execution: 20/20 MS15 Playwright scenarios passed (21 total tests including local-auth setup; 0 failures). Run: frontend/e2e/data-model/model-studio-field-constraints.spec.ts.

##### MS16: Entity AI assistance
Status: [done]
Objective: Verify entity AI proposal lifecycle.
- [done] **MS16-01**: Load AI examples. Expected result: Examples are displayed.
- [done] **MS16-02**: Select an example. Expected result: Prompt is populated.
- [done] **MS16-03**: Submit valid prompt. Expected result: AI request is submitted.
- [done] **MS16-04**: Submit empty prompt. Expected result: Request is blocked.
- [done] **MS16-05**: Submit while generating. Expected result: Duplicate request is blocked.
- [done] **MS16-06**: Receive proposal. Expected result: Proposal is displayed.
- [done] **MS16-07**: Regenerate proposal. Expected result: New proposal is requested.
- [done] **MS16-08**: Apply proposal. Expected result: Entity name, description and population populate form.
- [done] **MS16-09**: Record acceptance. Expected result: Acceptance activity API request is sent and returns HTTP 204.
- [done] **MS16-10**: Edit proposed values. Expected result: User can modify values before saving.
- [done] **MS16-11**: Cancel without save. Expected result: Specification remains unchanged.
- [done] **MS16-12**: Simulate AI error. Expected result: Error is displayed and retry is possible.

Validation evidence:
- Playwright command: `npx playwright test e2e/data-model/model-studio-entity-ai-assistance.spec.ts --grep "MS16" --workers=1`.
- Result: 13 passed in 35.6 seconds, comprising 12 MS16 scenarios and the local-auth setup.
- Each scenario uses an isolated data model and deterministic AI proposal responses.
- Acceptance activity was verified at the API request/response level. Database persistence was not independently asserted.


##### MS17: Field AI assistance
Status: [done]
Objective: Verify field AI proposal lifecycle.
- [done] **MS17-01**: Load field AI examples. Expected result: Examples are displayed.
- [done] **MS17-02**: Select example. Expected result: Prompt is populated.
- [done] **MS17-03**: Submit valid prompt. Expected result: AI request is submitted.
- [done] **MS17-04**: Submit empty prompt. Expected result: Request is blocked.
- [done] **MS17-05**: Submit duplicate request. Expected result: Duplicate request is blocked.
- [done] **MS17-06**: Receive field name and type proposal. Expected result: Proposal is displayed.
- [done] **MS17-07**: Receive identity strategy. Expected result: Valid identity configuration is displayed.
- [done] **MS17-08**: Receive generator and distribution. Expected result: Supported configuration is displayed.
- [done] **MS17-09**: Receive CLARIFY response. Expected result: Clarification message is displayed.
- [done] **MS17-10**: Receive UNSUPPORTED response. Expected result: Unsupported request is explained.
- [done] **MS17-11**: Simulate AI API error. Expected result: Error is displayed.
- [done] **MS17-12**: Regenerate proposal. Expected result: New proposal is requested.
- [done] **MS17-13**: Apply proposal. Expected result: Manual field form is populated.
- [done] **MS17-14**: Review and modify proposal. Expected result: User can change proposed values.
- [done] **MS17-15**: Save reviewed field. Expected result: Field is persisted.

##### MS18: Identity AI assistance
Status: [done]
Objective: Verify AI-assisted single and composite identity creation.
- [done] **MS18-01**: Check AI capability. Expected result: Availability is displayed.
- [done] **MS18-02**: AI unavailable. Expected result: Prompt and examples are disabled appropriately.
- [done] **MS18-03**: Submit single-identity example. Expected result: Request is accepted.
- [done] **MS18-04**: Submit composite-identity example. Expected result: Request is accepted.
- [done] **MS18-05**: Submit empty prompt. Expected result: Request is blocked.
- [done] **MS18-06**: Generate proposal. Expected result: Proposal is displayed.
- [done] **MS18-07**: Receive single-field proposal. Expected result: Correct field is proposed.
- [done] **MS18-08**: Receive composite proposal. Expected result: Multiple fields are proposed.
- [done] **MS18-09**: Receive CLARIFY response. Expected result: Clarification is displayed.
- [done] **MS18-10**: Receive UNSUPPORTED response. Expected result: Unsupported request is explained.
- [done] **MS18-11**: Simulate AI error. Expected result: Error is displayed.
- [done] **MS18-12**: Regenerate. Expected result: New proposal is requested.
- [done] **MS18-13**: Apply proposal. Expected result: Selected fields are updated.
- [done] **MS18-14**: Record acceptance. Expected result: Acceptance activity is recorded.
- [done] **MS18-15**: Save identity. Expected result: Reviewed identity is persisted.
- [done] **MS18-16**: Cancel after applying proposal. Expected result: Persisted identity remains unchanged.

##### MS19: Relationship AI assistance
Status: [done]
Objective: Verify AI-assisted relationship proposals.
- [done] **MS19-01**: Check AI capability and examples. Expected result: Availability is displayed.
- [done] **MS19-02**: Submit relationship prompt. Expected result: Request is accepted.
- [done] **MS19-03**: Submit empty prompt. Expected result: Request is blocked.
- [done] **MS19-04**: Receive source and target proposal. Expected result: Endpoints are displayed.
- [done] **MS19-05**: Receive type and participation proposal. Expected result: Proposed settings are displayed.
- [done] **MS19-06**: Receive CLARIFY response. Expected result: Clarification is displayed.
- [done] **MS19-07**: Receive UNSUPPORTED response. Expected result: Unsupported request is explained.
- [done] **MS19-08**: Simulate API error. Expected result: Error is displayed.
- [done] **MS19-09**: Regenerate proposal. Expected result: New proposal is requested.
- [done] **MS19-10**: Apply proposal. Expected result: All five settings populate the form.
- [done] **MS19-11**: Record acceptance. Expected result: Acceptance activity is recorded.
- [done] **MS19-12**: Apply proposal without compatible FK. Expected result: Relationship cannot be saved.
- [done] **MS19-13**: Save reviewed relationship. Expected result: Relationship is persisted.

##### MS20: Constraint AI assistance
Status: [done]
Objective: Verify AI-assisted constraint proposals.
- [done] **MS20-01**: Load examples. Expected result: Examples are displayed.
- [done] **MS20-02**: Submit prompt. Expected result: Request is accepted.
- [done] **MS20-03**: Submit empty prompt. Expected result: Request is blocked.
- [done] **MS20-04**: Receive proposal. Expected result: Entity, field, operator and value are displayed.
- [done] **MS20-05**: Receive CLARIFY response. Expected result: Clarification is displayed.
- [done] **MS20-06**: Receive UNSUPPORTED response. Expected result: Unsupported request is explained.
- [done] **MS20-07**: Simulate API error. Expected result: Error is displayed.
- [done] **MS20-08**: Regenerate. Expected result: New proposal is requested.
- [done] **MS20-09**: Apply proposal. Expected result: Constraint form is populated.
- [done] **MS20-10**: Verify field/operator/value. Expected result: Correct values appear.
- [done] **MS20-11**: Edit proposal value. Expected result: Only the intended value changes.
- [done] **MS20-12**: Record acceptance. Expected result: Acceptance activity is recorded.
- [done] **MS20-13**: Save reviewed constraint. Expected result: Constraint is persisted.

##### MS21: Specification Wizard navigation and state
Status: [done]
Objective: Verify navigation and CSV state management in the specification replacement workflow.
- [done] **MS21-01**: Open Specification Wizard for a selected data model. Expected result: Wizard opens with the correct model context.
- [done] **MS21-02**: Load the complete Aerospace sample. Expected result: All five CSV sections are populated with the expected sample content.
- [done] **MS21-03**: Navigate between the five CSV sections. Expected result: Each section displays its corresponding CSV content.
- [done] **MS21-04**: Edit CSV content and navigate between sections. Expected result: Edits remain intact.
- [done] **MS21-05**: Return from Model Validation to the Wizard. Expected result: Candidate CSV edits are preserved.
- [done] **MS21-06**: Leave the Wizard before applying a replacement. Expected result: The persisted specification remains unchanged.
- [done] **MS21-07**: Reopen the Wizard. Expected result: CSV content reflects the persisted specification.
- [done] **MS21-08**: Prepare a replacement candidate. Expected result: Candidate is prepared and the user is routed to Model Validation.
Evidence: Deployment candidate `20261127T082208Z-bfe1a5f8-62b9c0`; Playwright combined run: 9 passed, 0 failed (MS21-01 through MS21-08 plus isolated authentication setup). Reports and screenshots: `dist/test-runs/20261127T082208Z-bfe1a5f8-62b9c0/evidence/`.


##### MS22: CSV structure and conversion validation
Status: [done]
Objective: Verify CSV syntax, expected structure and basic value conversion in the Specification Wizard. Business and specification validation remain the responsibility of Model Validation.
- [done] **MS22-01**: Provide all five required CSV sections with valid headers. Expected result: CSV structure is accepted.
- [done] **MS22-02**: Omit required headers. Expected result: Missing headers are reported.
- [done] **MS22-03**: Provide unexpected columns. Expected result: Unexpected columns are reported.
- [done] **MS22-04**: Provide malformed CSV quoting or delimiters. Expected result: CSV parsing errors are reported.
- [done] **MS22-05**: Provide values that cannot be converted to the expected basic types. Expected result: Conversion errors are reported.
- [done] **MS22-06**: Provide multiple malformed rows. Expected result: Diagnostics identify the affected rows and errors.
- [done] **MS22-07**: Attempt candidate preparation with structural or conversion errors. Expected result: Candidate preparation is blocked.
- [done] **MS22-08**: Correct the reported CSV errors and retry. Expected result: Candidate preparation can proceed.

##### MS23: Candidate preparation and canonical validation
Status: [done]
Objective: Verify that prepared replacement candidates are validated by the canonical Model Validation service before persistence.
- [done] **MS23-01**: Prepare a structurally valid candidate. Expected result: Candidate is displayed in Model Validation.
- [done] **MS23-02**: Verify candidate entities and fields. Expected result: Model Validation reflects the submitted CSV definitions.
- [done] **MS23-03**: Verify identity definitions and ordering. Expected result: Identity fields and their positions are represented correctly.
- [done] **MS23-04**: Verify foreign-key and relationship mappings. Expected result: Candidate mappings are represented correctly.
- [done] **MS23-05**: Verify constraint definitions. Expected result: Candidate constraints are represented correctly.
- [done] **MS23-06**: Submit a structurally valid but canonically invalid candidate. Expected result: Canonical validation findings are displayed and replacement is blocked.
- [done] **MS23-07**: Submit a candidate with warnings but no blocking findings. Expected result: Warnings are displayed and an eligible replacement can proceed.
- [done] **MS23-08**: Return to the Wizard to correct candidate CSV. Expected result: Previous CSV edits are preserved and can be corrected.
- [done] **MS23-09**: Prepare and validate a candidate without applying it. Expected result: Persisted specification remains unchanged.

- [done] **MS23-10**: Validate advanced patterns supplied through CSV. Expected result: Supported expressions pass canonical validation; malformed or unsupported expressions produce actionable findings and block replacement.
- [done] **MS23-11**: Validate multiple fields with different advanced patterns. Expected result: Each field's expression is independently interpreted and validated, with findings associated with the correct field.

Evidence:
- APG Playwright regression: MS23-10 and MS23-11 passed. UI-triggered canonical validation accepted supported expressions and independently attributed malformed expressions to the correct fields. Combined generation and specification regression: 45 passed, including local authentication setup.
- Dedicated canonical validation Playwright regression: MS23-01 through MS23-11 passed, 12 passed including local authentication setup, 0 failed (29.9s). Coverage includes candidate preparation, entity and field definitions, composite identity ordering, foreign-key and relationship mappings, constraints, canonical FK type incompatibility, non-blocking relationship warnings, Wizard CSV preservation, validation without persistence, and advanced patterns.
- Backend regression coverage: capability diagnostic severity translation, canonical constraint validation, and CSV replacement round-trip preserve non-blocking relationship mapping warnings.


##### MS24: Replacement confirmation, persistence and stale protection
Status: [done]
Objective: Verify safe, complete replacement of the persisted specification.
- [done] **MS24-01**: Confirm a valid replacement. Expected result: All five CSV-managed sections are replaced.
- [done] **MS24-02**: Apply a replacement to a specification that contains unrelated top-level metadata. Expected result: The five CSV-managed sections are replaced and unrelated metadata is preserved.
- [done] **MS24-03**: Cancel the replacement confirmation. Expected result: Original persisted specification remains unchanged.
- [done] **MS24-04**: Attempt to apply an invalid candidate. Expected result: Replacement is rejected and original specification remains unchanged.
- [done] **MS24-05**: Modify the persisted specification after candidate preparation. Expected result: Stale revision is detected and replacement is rejected.
- [done] **MS24-06**: Submit a candidate with a mismatched CSV digest. Expected result: Candidate is rejected.
- [done] **MS24-07**: Simulate an apply API failure. Expected result: Persisted specification remains consistent and an actionable error is displayed.
- [done] **MS24-08**: Reload after successful replacement. Expected result: All five replaced sections are restored from persisted state.
- [done] **MS24-09**: Repeat or retry replacement submission. Expected result: No partial or duplicate replacement occurs and the final specification remains consistent.
- [done] **MS24-10**: Apply a CSV replacement containing advanced patterns. Expected result: Advanced pattern definitions are persisted exactly as submitted.
- [done] **MS24-11**: Export and reload a specification containing advanced patterns. Expected result: Exported and reloaded pattern definitions remain equivalent to the original persisted specification.

Evidence:
- APG Playwright regression: MS24-10 and MS24-11 passed. UI-confirmed replacement persisted exact pattern definitions, and export remained equivalent after reload. Both tests also passed in the combined 45-test generation and specification regression.
- Dedicated MS24 Playwright regression: MS24-01 through MS24-11 passed (12 passed including local authentication setup, 0 failed). Verified five-section replacement, metadata preservation, cancellation, invalid candidate rejection, stale revision protection, CSV digest mismatch, apply API failure handling, reload restoration, repeated submission rejection, and advanced-pattern persistence/export.

##### MS25: Model integrity and validation
Status: [done]
Objective: Verify the integrity of the specification, generated dataset, and persisted validation results.

- [done] **MS25-01**: Validate field schema. Expected result: Generated field definitions conform to the specification.
- [done] **MS25-02**: Validate field types. Expected result: Generated values conform to declared field types.
- [done] **MS25-03**: Validate field domains. Expected result: Generated values conform to configured domains.
- [done] **MS25-04**: Validate identity uniqueness. Expected result: Identity values are present and unique.
- [done] **MS25-05**: Validate semantic uniqueness. Expected result: UNIQUE semantic values are distinct.
- [done] **MS25-06**: Validate population completeness. Expected result: Generated record counts match expected population.
- [done] **MS25-07**: Validate semantic vocabulary. Expected result: Generated VOCABULARY values belong to the persisted vocabulary.
- [done] **MS25-08**: Verify detailed validation report. Expected result: Validation rules, statuses, diagnostics, and conformance results are consistent.
- [done] **MS25-09**: Verify compact validation summary. Expected result: Compact summary fields agree with the detailed validation report.

Validation evidence:
- Dedicated MS25 Playwright regression: 9 individually reported milestone tests in frontend/e2e/data-model/model-integrity-validation.spec.ts.
- Shared scenario setup creates one model, imports one specification, generates the dataset, and runs validation analysis once for the suite.
- Semantic VOCABULARY verification checks generated values against the persisted semantic artifact.
- Detailed validation coverage checks rule-level outcomes and the final conformance status.
- Compact summary coverage checks consistency with the detailed validation report.
- Backend validation regression: 69 tests passed across test_validator.py, test_validation_finalization.py, test_generation_validation_analysis_service.py, and test_generation_validation_api.py.
- TypeScript compilation: npx tsc --noEmit --pretty false completed successfully.
- No production application code was modified for MS25.

##### MS26: Persistence and recovery
Status: [done]
Objective: Verify that Model Studio changes survive reload and that failed operations preserve previously persisted state.

- [done] **MS26-01**: Entity deletion persistence. Expected result: Deleted entity remains absent after reload.
- [done] **MS26-02**: Field deletion persistence. Expected result: Deleted field remains absent after reload.
- [done] **MS26-03**: Failed entity deletion recovery. Expected result: Previously persisted entity remains unchanged.
- [done] **MS26-04**: Failed field deletion recovery. Expected result: Previously persisted field remains unchanged.
- [done] **MS26-05**: AI-reviewed entity persistence. Expected result: Reviewed entity values survive reload.
- [done] **MS26-06**: Failed entity update protection. Expected result: Original entity values remain persisted after a failed update.
- [done] **MS26-07**: Failed field update protection. Expected result: Original field configuration remains persisted after a failed update.

Validation evidence:
- Dedicated MS26 Playwright regression: 7 milestone tests passed (8 passed including local authentication setup, 0 failed).
- Entity and field deletion verified through UI reload and canonical specification retrieval.
- Failed entity and field deletion/update operations simulated HTTP 500 responses. Full canonical specification equality verified that persisted state remained unchanged.
- AI-reviewed entity creation verified edited proposal values through UI reload and canonical specification retrieval.
- No production application code was modified for MS26.

##### MS27: Error handling
Status: [done]
Objective: Verify uncovered error paths not already exercised by earlier milestones.
- [done] **MS27-01**: Proposal acceptance survives activity tracking failure. Expected result: Proposal values are applied even when acceptance activity recording returns an API error.
- [done] **MS27-02**: API-reported generation failure details are visible. Expected result: The generation page displays the failed job status and the error message returned by the API.

##### MS28: Integrated Model Studio journeys
Status: [done]
Objective: Verify the complete Aerospace Enterprise Model v2 journey from specification import through generation, validation and persisted result inspection.

Implementation:
- Reuses the canonical Aerospace CSV specification without modifying the fixture.
- Imports all five specification sections and confirms replacement.
- Reviews and accepts the derived population plan.
- Generates the complete 17-entity Aerospace dataset.
- Verifies generated artifacts and persisted generation results after reload.
- Runs generated-data validation and checks rule-level conformance.

Acceptance:
- [done] **MS28-01**: Import the complete Aerospace specification and accept its population plan. Expected result: All five specification sections are imported and the population plan is accepted.
- [done] **MS28-02**: Generate and verify the complete Aerospace dataset. Expected result: All 17 entities and 7,254 expected rows are generated, with validation evidence confirming schema, identity, population, domain, constraint, foreign-key and relationship conformance.
- [done] **MS28-03**: Reload and inspect generated results. Expected result: Generation job details and all entity artifact populations remain available after reload.

Completion evidence:
- Playwright integrated Aerospace journey passed; full run: 2/2 including local authentication.
- 17 entities and 7,254 generated rows verified.
- 114/114 conformance rules passed; zero failed or unevaluated rules.
- 19/19 foreign-key rules and 19/19 relationship-cardinality rules passed.
- 12/12 constraints passed.
- Coverage: 17/17 entities, 19/19 relationships and 12/12 constraints checked.
- Conformance status: CONFORMANT.
- Results and generated artifacts verified after page reload.
- Test: `frontend/e2e/data-model/model-studio-integrated-aerospace.spec.ts`.

##### MS29: Generation navigation and job context isolation
Status: [done]
Objective: Verify that navigation between Population and Generate does not leak execution state from a previously selected generation job.
- [done] **MS29-01**: Complete generation and navigate back to Population. Expected result: Population is displayed correctly.
- [done] **MS29-02**: Review and accept the population plan again. Expected result: Navigation returns to the job-less Generate route.
- [done] **MS29-03**: Open the job-less Generate route after a previous job has completed. Expected result: A clean landing page appears without stale job details, status, checkpoint or activity history.
- [done] **MS29-04**: Open the previous job-specific URL. Expected result: The previous job and its persisted execution details are restored.
- [done] **MS29-05**: Navigate between two job-specific URLs. Expected result: Job state and events remain isolated.
- [done] **MS29-06**: Refresh the job-less Generate route. Expected result: The page remains clean and does not restore an unrelated job.

##### MS30: Generation start retry and execution lifecycle
Status: [pending]
Objective: Verify that generation can be started, retried and recovered safely, that duplicate execution is prevented, and that the UI accurately reflects the persisted execution state.
- [done] **MS30-01**: Start generation from a newly created job. Expected result: The job transitions from CREATED into execution, and the UI reflects the actual backend execution state.
- [done] **MS30-02**: Retry a job in CREATED state. Expected result: Generation starts successfully using the existing job, without creating an unintended duplicate job or execution.
- [done] **MS30-03**: Attempt another start while the job is PREPARING or RUNNING. Expected result: Duplicate execution is prevented, the existing execution remains unaffected, and the second request receives a controlled response rather than an unhandled server error. E2E evidence: `ms30-03-duplicate-start-rejected.json`; verified HTTP 409, unchanged running job state and generated rows, and successful completion of the original execution.
- [done] **MS30-04**: Verify retry failure handling. Expected result: A failed start or retry leaves the job in a consistent, recoverable state, and the user receives an actionable error. E2E evidence: `ms30-04-failed-start-retry-recovered.json`; verified visible failure feedback, persisted CREATED state, successful retry and completion of the same job.
- [pending] **MS30-05**: Verify interrupted job handling. Expected result: Resuming an interrupted job follows its persisted checkpoint and existing execution context rather than starting an unrelated execution or losing previously completed work.
- [pending] **MS30-06**: Verify terminal job behavior. Expected result: Completed and partially completed jobs expose only the actions appropriate to their persisted execution state, and the UI does not offer invalid lifecycle transitions.

##### MS31: Generation event stream and recovery
Status: [done]
Objective: Verify that the generation UI receives and presents the correct execution events and recovers from connection interruptions.

Implementation:
- Frontend generation execution store reconnects after retryable SSE failures and unexpected stream completion.
- Reconnection uses progressive delays of 1, 2, 4, 8, 16 and 30 seconds, with the retry counter reset after a stable connection.
- Reconnection is limited to active job states: PREPARING, QUEUED and RUNNING.
- A recovered JOB_SNAPSHOT triggers a refresh of the persisted generation checkpoint.
- Backend provides an opt-in chunk-boundary synchronization gate for deterministic E2E interruption and recovery testing. It is enabled only when FORGE_E2E_GENERATION_GATE_DIR is configured and has a bounded 60-second wait.

Suite and test-case tracking:
- [done] **MS31-01**: Connect to a running job. Expected result: Current job state is displayed through the received job snapshot.
- [done] **MS31-02**: Receive generation events. Expected result: CHUNK_COMMITTED events update UI progress and saved checkpoint information.
- [done] **MS31-03**: Disconnect from the event stream. Expected result: Backend execution continues independently; a pause request at a committed chunk boundary leaves a persisted, recoverable checkpoint.
- [done] **MS31-04**: Reconnect to a paused job. Expected result: Persisted execution state and checkpoint are recovered, and the existing job can be resumed.
- [done] **MS31-05**: Verify checkpoint recovery. Expected result: Resumed checkpoint rows and chunks agree with persisted generation state, with chunk artifact integrity metadata present.
- [done] **MS31-06**: Switch between jobs during event-stream activity. Expected result: Events from one job never update another job's state.

Completion evidence:
- All six MS31 Playwright scenarios passed sequentially; the run reported 7/7 including local authentication.
- Focused MS31-06 run passed 2/2, including local authentication.
- Backend generation regression suite: 636 passed.
- Backend generation control tests: 15 passed.
- Frontend production build: passed. Existing bundle-budget, CSS-budget and unused-import warnings remain.
- The MS31 scenarios attach JSON evidence for connection snapshots, committed events, disconnect behavior, pause state, reconnect, checkpoint consistency and job event-stream isolation.
- Latest isolated deployment release candidate `20261201T084419Z-509adffa-efa66d` passed candidate archive validation and release eligibility checks.
- Backend regression suite: 1051/1051 passed.
- Isolated deployment Playwright E2E: 150/150 automated tests passed; real-email E2E: 1/1 passed.
##### MS32: AI Generation Configuration
Status: [done]
Objective: Verify that AI generation settings can be viewed, configured and persisted independently for each data model, and that generation jobs use an immutable snapshot of the effective configuration.

Visibility and access:
- [done] **MS32-01**: Open Generate for a model containing semantic fields. Expected result: AI Configuration is displayed beside Start Generation.
- [done] **MS32-02**: Open Generate for a deterministic-only model. Expected result: AI Configuration is not displayed.
- [done] **MS32-03**: Open AI Configuration. Expected result: Configuration modal opens for the selected data model.
- [done] **MS32-04**: Verify provider configuration. Expected result: Administrator-managed provider and model information is displayed read-only.
- [done] **MS32-05**: Open configuration as a viewer. Expected result: Settings are visible but cannot be modified or saved.
- [done] **MS32-06**: Open configuration as an owner or contributor. Expected result: Permitted generation settings can be modified.

Configuration editing and persistence:
- [done] **MS32-07**: Change thinking level. Expected result: Low, Medium and High selection cards work correctly.
- [done] **MS32-08**: Change temperature. Expected result: Slider updates the selected value within its supported range.
- [done] **MS32-09**: Change Top P. Expected result: Slider updates the selected value within its supported range.
- [done] **MS32-10**: Change Top K. Expected result: Optional Top K value is configured correctly.
- [done] **MS32-11**: Save configuration. Expected result: Overrides are persisted against the selected data model.
- [done] **MS32-12**: Reload configuration. Expected result: Saved values are restored from persisted configuration.
- [done] **MS32-13**: Restore defaults. Expected result: Data-model overrides are removed and effective system defaults are restored.
- [done] **MS32-14**: Close without saving. Expected result: Unsaved changes are discarded.

Data-model isolation:
- [done] **MS32-15**: Configure two different data models. Expected result: Each model retains its own independent configuration.
- [done] **MS32-16**: Update one model's configuration. Expected result: The other model's settings remain unchanged.

Generation integration and snapshot:
- [done] **MS32-17**: Start generation with saved AI configuration. Expected result: The generation job captures the effective configuration at creation.
- [done] **MS32-18**: Change configuration after job creation. Expected result: Existing job retains its original configuration snapshot.
- [done] **MS32-19**: Resume an interrupted generation job. Expected result: Original configuration snapshot is reused rather than loading current model settings.
- [done] **MS32-20**: Start a subsequent generation after changing configuration. Expected result: New job captures the newly saved effective configuration.

Verification evidence:
- [done] Record UI, API, persistence and job-snapshot evidence through the MS32 Playwright acceptance suite.
- [pending] Verify that configuration changes do not affect deterministic generation, identity allocation, relationships, foreign keys or validation.
- [done] Full MS32 Playwright run: 21/21 tests passed (20 MS32 acceptance cases plus local authentication setup); completed in 2.5 minutes using one worker.

- Overall release validation: 1202/1202 tests passed.

Execution order and restart plan:
- [pending] Complete review and validation of the current generation navigation and retry changes before E2E implementation.
- [pending] Investigate cross-platform file persistence and establish the backend regression contract.
- [pending] Resume the existing Model Studio catalogue at MS09; preserve its current acceptance cases.
- [pending] Migrate existing E2E setup flows to the replacement workflow:
  - Update `frontend/e2e/data-model/model-studio.fixtures.ts` and its populated specification helper.
  - Update the Aerospace import journey in `frontend/e2e/data-model/data-model-setup.spec.ts`.
  - Update specification setup helpers in `model-studio-field-generation.spec.ts`, `model-studio-generation-lifecycle.spec.ts` and `model-studio-generation-navigation.spec.ts`.
  - Replace obsolete additive-import selectors and assertions with candidate preparation, Model Validation and replacement confirmation.
  - Verify dependent Model Studio and generation E2E suites continue to pass.
- [pending] Continue MS10-MS27 in the established order, subject to investigation findings and agreed priorities.
- [done] Implement MS29 generation navigation and job context isolation coverage. MS31-01 through MS31-06 generation event-stream and recovery coverage is implemented and verified. MS30 retains its outstanding cases.
- [done] Implement and verify MS32 AI Generation Configuration E2E coverage. All 20 acceptance cases passed in the full Playwright run (21/21 including authentication setup).

- [done] Complete MS28 integrated Aerospace Enterprise Model v2 acceptance. The integrated Aerospace E2E journey passed with 114/114 validation rules and persisted result verification.

Additional suite-specific acceptance checks and implementation notes:

- [done] MS08: Verify that POISSON is rejected for INTEGER and DECIMAL generation because it is not supported by the current validator and generator, despite appearing in the shared distribution vocabulary.
- [pending] MS16: After applying and reviewing an entity AI proposal, save the entity and reload the specification to verify persistence. Acceptance activity and specification persistence are separate operations.
- [pending] MS25: Verify that rule-level statuses remain independently observable as PASSED, FAILED and NOT_EVALUATED.

Cross-cutting evidence required for each applicable test case:
- [pending] Record preconditions, including the data model, entities, fields and dependencies.
- [pending] Record the Playwright UI action and visible result, including dialogs, status, validation messages or notifications.
- [pending] Verify applicable API request payloads, response statuses and validation behavior.
- [pending] Verify persisted specification JSON against the reviewed values.
- [pending] Verify generated output schema, values, keys, references and record counts where applicable.
- [pending] Verify recovery behavior, including cancellation, retry, reload or error handling.

AI-specific execution requirements:
- [pending] Verify proposal generation as a distinct step.
- [pending] Verify applying a proposal to the manual form or selection as a distinct step.
- [pending] Verify the user can review and modify proposed values before saving.
- [pending] Verify saving the reviewed specification as a distinct operation.
- [pending] Reload and independently verify the persisted values.
- [pending] Verify acceptance activity separately; it must not be treated as equivalent to specification persistence.

Execution layers:
- [pending] Authoring flows: Playwright coverage for entities, fields, keys, FKs, relationships, constraints and AI assistance.
- [pending] Specification replacement flows: Playwright coverage for CSV editing, structural checks, candidate preparation, canonical Model Validation, confirmation, persistence and stale-state protection.
- [pending] Backend regression: Pytest coverage for specification validation, generation, identity, FK, relationship and constraint logic.
- [pending] Frontend build validation: Angular production build.
- [pending] Integrated E2E: Playwright journeys using Aerospace Enterprise Model v2.
- [pending] Output verification: automated assertions against generated files and actual data correctness.

Aerospace Enterprise Model v2 output verification:
- [pending] Verify entity and field presence.
- [pending] Verify field types and formats.
- [pending] Verify expected record counts.
- [pending] Verify single-field and composite identity uniqueness.
- [pending] Verify FK references and parent-child mapping.
- [pending] Verify relationship cardinality and participation.
- [pending] Verify constraint conformance.
- [pending] Verify semantic value behavior.
- [pending] Verify generated CSV files and headers.
- [pending] Verify there are no missing, unexpected or malformed values.
- [pending] Use fixed seeds wherever the generation interface supports them.
- [pending] For statistical distributions, use sufficiently large populations and tolerances rather than expecting a particular random sequence.

Exit criteria:
- [pending] All 32 suites and their listed test cases are implemented and passing.
- [pending] UI behavior and applicable API/specification persistence outcomes are verified.
- [pending] AI proposal, apply, review, save and reload stages are independently verified.
- [done] AI generation configuration visibility, permissions, model isolation,
  persistence, defaults and editing behavior are verified.
- [done] Generation jobs retain their captured AI configuration through
  configuration changes, interruption and resume.

- [pending] CSV structural validation, candidate preparation, canonical validation, replacement confirmation, persistence and stale-state protection are verified.
- [pending] Aerospace Enterprise Model v2 integrated workflows are executed successfully.
- [pending] Generated datasets and output files are checked for schema, types, formats, record counts, identities, foreign keys, relationships, constraints and semantic behavior.
- [pending] Backend Pytest regression suite passes.
- [pending] Frontend production build passes.
- [pending] Execution evidence and relevant commit references are recorded.

Completion evidence:
- To be populated incrementally as individual test cases and suites are completed.

---
#### WP-07: Full Release Candidate acceptance
Priority: P1

Scope:
- Execute all applicable scenarios in Section 7.
- Run the full regression suite.
- Review known limitations and deferred capabilities.
- Verify installation, configuration and operational requirements.
- Prepare release notes and RC sign-off evidence.

Exit criteria:
- All P0 work packages are complete.
- P1 work is complete or explicitly accepted as a release limitation.
- P2 work is explicitly deferred or included by an agreed scope decision.
- All supported end-to-end UI scenarios pass.
- No unresolved release-blocking defect remains.
- RC 1.0 is approved for release-candidate use.

### Deferred capability scope

The following work is not automatically part of RC 1.0:
- REL-01: Full logical MANY_TO_MANY relationship support.
- SEM-03: Semantic uniqueness as an additional quality metric.
- NUM-04: Numeric cross-field constraints.

These remain visible in the engineering backlog. They may be promoted into RC scope only through an explicit decision.


## 1. Audit status and agreed decisions

### Completed investigations

- [done] GEN-AUDIT-01: Semantic uniqueness across chunks,
  persisted semantic values and resumed generation.
- [done] GEN-AUDIT-02: Population planning and identity capacity,
  including composite identities and relationship-backed dimensions.
- [done] GEN-AUDIT-03: Artifact integrity and generation recovery.
- [done] GEN-AUDIT-04: Quality measurement completeness and accuracy.
- [done] GEN-AUDIT-05: Specification compliance.
- [done] GEN-AUDIT-06: Semantic uniqueness.
- [done] GEN-AUDIT-07: Population planning and identity capacity.
- [done] GEN-AUDIT-08: MANY_TO_MANY relationship support.
- [done] GEN-AUDIT-09: Activity persistence and concurrency.
- [done] GEN-AUDIT-10: Activity metadata exposure.
- [done] GEN-AUDIT-11: Activity event taxonomy and product coverage.

The above indicate that source investigations have been completed.
They do not indicate that corrective work or end-to-end acceptance has passed.

### Open engineering investigation: Cross-platform file persistence

Status: [pending]
Objective: Establish and verify a genuinely cross-platform file-persistence design across macOS, Windows and Linux. This is an engineering and backend-regression investigation, not an E2E suite by default.

Scope:
- [pending] Atomic file writes and replacement semantics.
- [pending] Durability guarantees after successful persistence.
- [pending] Safe concurrent readers and writers.
- [pending] Cross-platform locking and process coordination.
- [pending] Recovery from interrupted or partially completed writes.
- [pending] Consistency between generation jobs, checkpoints and persisted artifacts.
- [pending] Filesystem behavior and guarantees across supported operating systems.
- [pending] Backend regression tests for the agreed persistence contract.

Acceptance:
- [pending] Architecture and failure modes are documented before corrective implementation.
- [pending] No database is introduced; file-based persistence remains the design.
- [pending] Atomicity, durability, concurrency safety and recovery guarantees are demonstrated.
- [pending] Backend regression tests pass.
- [pending] Any necessary UI-level acceptance scenarios are identified separately after the architecture and backend behavior are established.

(forge) e10936535@INM138734 forge %

---

## 7. End-to-end FORGE UI acceptance

Acceptance must be performed through the FORGE UI.
Source inspection and automated tests are supporting evidence, not UI
acceptance proof.

### 7.1 Core generation scenario

Use a fresh data model.

Scenario:
- Parent entity: 125 rows, chunks of 50, 50 and 25.
- Child entity: 275 rows, chunks of 50, 50, 50, 50, 50 and 25.
- Child foreign key references the parent identity.
- Optionally include a grandchild entity referencing the child.
- Use a chunk size of 50.
- Do not use alternate-key foreign keys in this scenario because current
  specification validation restricts FK targets to declared identity fields.

Verify:
- Parent-before-child execution.
- Complete parent key availability.
- Valid foreign-key references across all chunks.
- Exact requested row counts.
- Correct final partial chunks.
- Identity uniqueness.
- Validation results and conformance status.
- Quality metrics and unavailable metric presentation.
- Complete exported CSV files.
- Results UI agrees with actual generated data.

### 7.2 Semantic uniqueness scenario

- Include a semantic UNIQUE field.
- Generate multiple chunks.
- Verify uniqueness across the complete output.
- Interrupt and resume generation.
- Verify persisted semantic state and final uniqueness.

### 7.3 Recovery scenario

- Interrupt a multi-chunk generation.
- Resume through the UI.
- Verify checkpoint reconciliation, chunk completeness, row counts and
  final artifact consistency.
- Compare with an uninterrupted run using the same specification and seed
  where deterministic equivalence is expected.

### 7.4 Specification and validation scenario

- Exercise invalid and warning-only specifications.
- Verify invalid specifications are blocked before job creation.
- Verify warning-only specifications remain eligible for generation.
- Verify execution status remains separate from conformance status.
- Verify NOT_EVALUATED findings are not presented as successful checks.

### 7.5 Activity scenario

- Verify generation start and terminal activity events.
- Verify cancellation activity behavior once its product decision is made.
- Verify actor, target and data-model descriptions.
- Verify no raw metadata or internal identifiers are exposed.
- Verify unknown presentation values do not break the activity feed.

### 7.6 MANY_TO_MANY scenario

Pending implementation and product contract.
Verify both endpoints, mandatory/optional participation, duplicate association
prevention, composite identities, chunk boundaries, recovery and quality
reporting.

---

### 7.7 AI Generation Configuration scenario

Use a data model containing semantic generation fields and a separate
deterministic-only model.

Scenario:
- Verify AI Configuration visibility and modal access.
- Verify administrator-managed provider and model information.
- Verify viewer and owner/contributor permissions.
- Change and save generation settings through the UI.
- Reload and verify persisted configuration.
- Restore system defaults and verify the effective configuration.
- Verify independent configurations across two data models.
- Start generation and verify the effective configuration snapshot.
- Modify model configuration after job creation and verify the existing job
  remains unchanged.
- Interrupt and resume a job and verify its original snapshot is retained.
- Start a new job and verify it uses the newly saved configuration.

Verify:
- UI state and user-visible feedback.
- Applicable API requests and response statuses.
- Persisted model-specific configuration.
- Effective configuration captured by each generation job.
- Snapshot stability after configuration changes and during job recovery.

## 8. Engineering principles

- Specification remains the source of truth.
- Do not change code merely to accommodate the current specification.
- Preserve existing working-tree changes.
- Complete investigations before implementing agreed fixes.
- Distinguish implementation defects from capabilities not yet supported by
  the specification.
- Do not silently convert unavailable evidence into successful outcomes.
- Preserve independent generation and validation statuses.
- Reuse existing tests and avoid duplicate coverage.
- Perform end-to-end acceptance through the FORGE UI.
- Do not commit or push without explicit approval.
