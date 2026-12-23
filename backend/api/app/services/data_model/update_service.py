"""File: update_service.py

Data Model Update Service

Author:
-------
Ranjoy Sen

Purpose:
--------
Coordinate authorized updates to FORGE data models.

Responsibilities:
-----------------
- Enforce data model edit authorization.
- Normalize updated data model attributes.
- Detect changes to data model fields.
- Build descriptive activity metadata.
- Record data model update activity.
"""

from app.constants.activity import ActivityType
from app.interfaces.data_model import DataModel
from app.interfaces.data_model_repository import DataModelRepository
from app.services.activity.activity_service import ActivityService
from app.services.data_model.data_model_access_service import DataModelAccessService
from app.services.data_model.normalization import normalize_tags


class DataModelUpdateService:
    def __init__(
        self,
        data_model_repository: DataModelRepository,
        activity_service: ActivityService,
        data_model_access_service: DataModelAccessService,
    ) -> None:
        self._data_model_repository = data_model_repository
        self._activity_service = activity_service
        self._data_model_access_service = data_model_access_service

    def update_data_model(
        self,
        data_model_id: str,
        actor_user_id: str,
        name: str,
        description: str,
        color: str,
        tags: list[str],
    ) -> DataModel | None:
        """Update a FORGE data model when the actor has edit permission."""

        if not self._data_model_access_service.can_edit(
            data_model_id=data_model_id,
            user_id=actor_user_id,
        ):
            return None

        existing_data_model = self._data_model_repository.get_by_id_any(
            data_model_id=data_model_id,
        )

        if existing_data_model is None:
            return None

        owner_user_id = existing_data_model.owner_user_id

        normalized_name = name.strip()
        normalized_description = description.strip()
        normalized_tags = normalize_tags(tags)

        if not normalized_name:
            normalized_name = "Untitled Data Model"

        data_model = self._data_model_repository.update(
            data_model_id=data_model_id,
            owner_user_id=owner_user_id,
            name=normalized_name,
            description=normalized_description,
            color=color,
            tags=normalized_tags,
        )

        if data_model is not None:
            changes: list[dict[str, object]] = []

            if (
                existing_data_model is not None
                and existing_data_model.name != data_model.name
            ):
                changes.append(
                    {
                        "field": "name",
                        "from": existing_data_model.name,
                        "to": data_model.name,
                    }
                )

            if (
                existing_data_model is not None
                and existing_data_model.description
                != data_model.description
            ):
                changes.append(
                    {
                        "field": "description",
                        "from": existing_data_model.description,
                        "to": data_model.description,
                    }
                )

            if (
                existing_data_model is not None
                and existing_data_model.color != data_model.color
            ):
                changes.append(
                    {
                        "field": "color",
                        "from": existing_data_model.color,
                        "to": data_model.color,
                    }
                )

            if (
                existing_data_model is not None
                and existing_data_model.tags != data_model.tags
            ):
                changes.append(
                    {
                        "field": "tags",
                        "from": existing_data_model.tags,
                        "to": data_model.tags,
                    }
                )

            metadata: dict[str, object] = {
                "data_model_name": data_model.name,
                "changes": changes,
            }

            if len(changes) == 1 and changes[0]["field"] == "name":
                title = "Renamed Data Model"
                description = (
                    f"Renamed Data Model "
                    f"'{changes[0]['from']}' to '{changes[0]['to']}'"
                )
            elif len(changes) == 1 and changes[0]["field"] == "description":
                title = "Updated Data Model description"
                description = (
                    f"Updated the description of Data Model "
                    f"'{data_model.name}'"
                )
            elif len(changes) == 1 and changes[0]["field"] == "tags":
                previous_tags = {
                    str(tag).lower(): str(tag)
                    for tag in changes[0]["from"]
                }
                current_tags = {
                    str(tag).lower(): str(tag)
                    for tag in changes[0]["to"]
                }

                added_tags = [
                    current_tags[key]
                    for key in current_tags
                    if key not in previous_tags
                ]
                removed_tags = [
                    previous_tags[key]
                    for key in previous_tags
                    if key not in current_tags
                ]

                if added_tags and removed_tags:
                    title = "Updated Data Model tags"
                    description = (
                        f"Updated tags for Data Model "
                        f"'{data_model.name}': "
                        f"added {', '.join(repr(tag) for tag in added_tags)} "
                        f"and removed {', '.join(repr(tag) for tag in removed_tags)}"
                    )
                elif added_tags:
                    title = "Updated Data Model tags"
                    description = (
                        f"Added {', '.join(repr(tag) for tag in added_tags)} "
                        f"to Data Model '{data_model.name}'"
                    )
                elif removed_tags:
                    title = "Updated Data Model tags"
                    description = (
                        f"Removed {', '.join(repr(tag) for tag in removed_tags)} "
                        f"from Data Model '{data_model.name}'"
                    )
                else:
                    title = "Updated Data Model tags"
                    description = (
                        f"Updated tags for Data Model "
                        f"'{data_model.name}'"
                    )
            elif len(changes) == 1 and changes[0]["field"] == "color":
                title = "Changed Data Model appearance"
                description = (
                    f"Changed the appearance of Data Model "
                    f"'{data_model.name}'"
                )
            elif changes:
                field_labels = {
                    "name": "name",
                    "description": "description",
                    "color": "appearance",
                    "tags": "tags",
                }

                changed_fields = [
                    field_labels[str(change["field"])]
                    for change in changes
                ]

                if len(changed_fields) == 2:
                    changed_summary = (
                        f"{changed_fields[0]} and {changed_fields[1]}"
                    )
                else:
                    changed_summary = (
                        ", ".join(changed_fields[:-1])
                        + f", and {changed_fields[-1]}"
                    )

                title = "Updated Data Model"
                description = (
                    f"Updated {changed_summary} for Data Model "
                    f"'{data_model.name}'"
                )
            else:
                title = "Updated Data Model"
                description = (
                    f"Updated Data Model '{data_model.name}'"
                )

            self._activity_service.record(
                owner_user_id=owner_user_id,
                actor_user_id=actor_user_id,
                activity_type=ActivityType.DATA_MODEL_UPDATED,
                title=title,
                description=description,
                data_model_id=data_model.data_model_id,
                metadata=metadata,
            )

        return data_model
