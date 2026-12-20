"""
Combined specification API router.

Author:
-------
Ranjoy Sen

Purpose:
--------
Organize FORGE specification API functionality.

Responsibilities:
-----------------
- Aggregate specification API endpoint routers.
- Preserve the existing data-model API prefix and tag.
- Expose one router for application registration.
"""
from fastapi import APIRouter
from .specification import router as specification_router
from .population import router as population_router
from .entities import router as entities_router
from .entity_population import router as entity_population_router
from .fields import router as fields_router
from .foreign_keys import router as foreign_keys_router
from .relationships import router as relationships_router
from .constraints import router as constraints_router
from .import_export import router as import_export_router
from .replacement import router as replacement_router

router = APIRouter(prefix="/data-models", tags=["Specifications"])
router.include_router(specification_router)
router.include_router(population_router)
router.include_router(entities_router)
router.include_router(entity_population_router)
router.include_router(fields_router)
router.include_router(foreign_keys_router)
router.include_router(relationships_router)
router.include_router(constraints_router)
router.include_router(import_export_router)
router.include_router(replacement_router)

# ---------------------------------------------------------------------
# Backward-compatible exports from the former specification.py module.
# ---------------------------------------------------------------------

"""
Specification API compatibility entry point.

Author:
-------
Ranjoy Sen

Purpose:
--------
Preserve the original specification API module interface.

Responsibilities:
-----------------
- Expose the combined specification API router.
- Re-export all specification API endpoint functions.
- Forward patched shared dependencies to extracted endpoint modules.
"""

import sys
import types

from app.api.specification.dependencies import (
    population_service,
    specification_service,
    specification_validation_service,
    data_model_access_service,
    activity_service,
    data_model_repository,
    specification_import_service,
    specification_csv_replacement_service,
    specification_csv_export_service,
    specification_import_repository,
    logger,
    _require_valid_specification_for_progression,
)
from app.api.specification.replacement.helpers import (
    _replacement_csv_digest,
    _replacement_summary,
)

from app.api.specification.specification import (
    get_specification,
    save_specification,
    validate_specification,
)

from app.api.specification.population import (
    get_population_plan,
    build_population_candidate,
    accept_population_plan,
)

from app.api.specification.entities import (
    create_entity,
    update_entity,
    update_entity_identity,
    delete_entity,
)

from app.api.specification.entity_population import (
    update_entity_population_scaling,
    update_entity_population,
)

from app.api.specification.fields import (
    create_field,
    update_field,
    delete_field,
)

from app.api.specification.foreign_keys import (
    create_foreign_key,
    update_foreign_key,
    delete_foreign_key,
)

from app.api.specification.relationships import (
    create_relationship,
    update_relationship,
    delete_relationship,
)

from app.api.specification.constraints import (
    create_constraint,
    update_constraint,
    delete_constraint,
)

from app.api.specification.import_export import (
    specification_import_preview,
    specification_import_apply,
)

from app.api.specification.replacement.export import (
    specification_replacement_export,
)

from app.api.specification.replacement.preview import (
    specification_replacement_preview,
)

from app.api.specification.replacement.validation import (
    specification_replacement_validate,
)

from app.api.specification.replacement.apply import (
    specification_replacement_apply,
)

__all__ = [
    "router",
    'population_service',
    'specification_service',
    'specification_validation_service',
    'data_model_access_service',
    'activity_service',
    'data_model_repository',
    'specification_import_service',
    'specification_csv_replacement_service',
    'specification_csv_export_service',
    'specification_import_repository',
    'logger',
    '_require_valid_specification_for_progression',
    '_replacement_csv_digest',
    '_replacement_summary',
    'get_specification',
    'save_specification',
    'validate_specification',
    'get_population_plan',
    'build_population_candidate',
    'accept_population_plan',
    'create_entity',
    'update_entity',
    'update_entity_identity',
    'delete_entity',
    'update_entity_population_scaling',
    'update_entity_population',
    'create_field',
    'update_field',
    'delete_field',
    'create_foreign_key',
    'update_foreign_key',
    'delete_foreign_key',
    'create_relationship',
    'update_relationship',
    'delete_relationship',
    'create_constraint',
    'update_constraint',
    'delete_constraint',
    'specification_import_preview',
    'specification_import_apply',
    'specification_replacement_export',
    'specification_replacement_preview',
    'specification_replacement_validate',
    'specification_replacement_apply',
]


class _SpecificationCompatibilityModule(types.ModuleType):
    """Forward patched shared dependencies to extracted API modules."""

    def __setattr__(self, name, value):
        super().__setattr__(name, value)

        if name not in __all__:
            return

        prefix = "app.api.specification."

        for module_name, module in tuple(sys.modules.items()):
            if (
                module_name.startswith(prefix)
                and isinstance(module, types.ModuleType)
                and hasattr(module, name)
            ):
                setattr(module, name, value)


sys.modules[__name__].__class__ = _SpecificationCompatibilityModule
