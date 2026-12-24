"""File: activity_description.py

Workspace Activity Description

Author:
-------
Ranjoy Sen

Purpose:
--------
Build human-readable descriptions for FORGE workspace activity events.

Responsibilities:
-----------------
- Describe data model creation, deletion, and updates.
- Explain data model access and role changes.
- Describe population and specification events.
- Describe AI proposal lifecycle events.
- Provide consistent actor and target naming in descriptions.
"""

from app.interfaces.activity import Activity
from app.constants.activity import ActivityType
from app.constants.data_model_access import DataModelAccessRole


def build_activity_description(
    activity: Activity,
    actor_name: str,
    target_name: str | None,
    data_model: str,
) -> str:
    """Build a human-readable Workspace activity description."""

    activity_type = ActivityType(activity.type)
    metadata = activity.metadata or {}

    if activity_type == ActivityType.DATA_MODEL_CREATED:
        return f"{actor_name} created '{data_model}'"

    if activity_type == ActivityType.DATA_MODEL_DELETED:
        return f"{actor_name} deleted '{data_model}'"

    if activity_type == ActivityType.DATA_MODEL_UPDATED:
        changes = metadata.get("changes", [])

        if isinstance(changes, list) and len(changes) == 1:
            change = changes[0]

            if isinstance(change, dict):
                field = change.get("field")

                if field == "name":
                    previous_name = change.get("from")
                    new_name = change.get("to")

                    if isinstance(previous_name, str) and isinstance(
                        new_name,
                        str,
                    ):
                        return (
                            f"{actor_name} renamed "
                            f"'{previous_name}' to '{new_name}'"
                        )

                if field == "description":
                    return (
                        f"{actor_name} updated the description "
                        f"of '{data_model}'"
                    )

                if field == "color":
                    return (
                        f"{actor_name} changed the appearance "
                        f"of '{data_model}'"
                    )

                if field == "tags":
                    previous_tags = {
                        str(tag).lower(): str(tag)
                        for tag in change.get("from", [])
                    }
                    current_tags = {
                        str(tag).lower(): str(tag)
                        for tag in change.get("to", [])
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
                        return (
                            f"{actor_name} updated tags for "
                            f"'{data_model}': added "
                            f"{', '.join(repr(tag) for tag in added_tags)} "
                            f"and removed "
                            f"{', '.join(repr(tag) for tag in removed_tags)}"
                        )

                    if added_tags:
                        return (
                            f"{actor_name} added "
                            f"{', '.join(repr(tag) for tag in added_tags)} "
                            f"to '{data_model}'"
                        )

                    if removed_tags:
                        return (
                            f"{actor_name} removed "
                            f"{', '.join(repr(tag) for tag in removed_tags)} "
                            f"from '{data_model}'"
                        )

        if isinstance(changes, list) and changes:
            fields = [
                str(change.get("field"))
                for change in changes
                if isinstance(change, dict) and change.get("field")
            ]

            field_labels = {
                "name": "name",
                "description": "description",
                "color": "appearance",
                "tags": "tags",
            }

            labels = [
                field_labels.get(field, field)
                for field in fields
            ]

            if len(labels) == 2:
                changed_summary = f"{labels[0]} and {labels[1]}"
            elif len(labels) > 2:
                changed_summary = (
                    ", ".join(labels[:-1])
                    + f", and {labels[-1]}"
                )
            elif labels:
                changed_summary = labels[0]
            else:
                changed_summary = "details"

            return (
                f"{actor_name} updated {changed_summary} "
                f"for '{data_model}'"
            )

        return f"{actor_name} updated '{data_model}'"

    if activity_type == ActivityType.DATA_MODEL_ACCESS_GRANTED:
        role = metadata.get("role", DataModelAccessRole.VIEWER)
        role_label = str(role).capitalize()

        if target_name:
            return (
                f"{actor_name} shared '{data_model}' with "
                f"{target_name} as {role_label}"
            )

        return (
            f"{actor_name} granted {role_label} access "
            f"to '{data_model}'"
        )

    if activity_type == ActivityType.DATA_MODEL_ACCESS_ROLE_CHANGED:
        previous_role = metadata.get("from_role")
        new_role = metadata.get("to_role")

        if target_name and previous_role and new_role:
            return (
                f"{actor_name} changed {target_name}'s access to "
                f"'{data_model}' from "
                f"{str(previous_role).capitalize()} to "
                f"{str(new_role).capitalize()}"
            )

        if target_name and new_role:
            return (
                f"{actor_name} changed {target_name}'s access to "
                f"'{data_model}' to "
                f"{str(new_role).capitalize()}"
            )

        return f"{actor_name} changed access to '{data_model}'"

    if activity_type == ActivityType.DATA_MODEL_ACCESS_REVOKED:
        if target_name:
            return (
                f"{actor_name} removed {target_name}'s access "
                f"to '{data_model}'"
            )

        return f"{actor_name} revoked access to '{data_model}'"

    if activity_type == ActivityType.POPULATION_PLAN_ACCEPTED:
        return f"{actor_name} accepted the population plan for '{data_model}'"

    if activity_type == ActivityType.SPECIFICATION_SAVED:
        if metadata.get("source") == "ai":
            return (
                f"{actor_name} saved an AI-generated specification "
                f"for '{data_model}'"
            )
        return f"{actor_name} saved the specification for '{data_model}'"

    if activity_type in {
        ActivityType.AI_PROPOSAL_GENERATED,
        ActivityType.AI_PROPOSAL_ACCEPTED,
        ActivityType.AI_PROPOSAL_REGENERATED,
        ActivityType.AI_PROPOSAL_DISMISSED,
    }:
        proposal_type = metadata.get("proposal_type", "data")
        if not isinstance(proposal_type, str) or not proposal_type.strip():
            proposal_type = "data"

        action = {
            ActivityType.AI_PROPOSAL_GENERATED: "generated",
            ActivityType.AI_PROPOSAL_ACCEPTED: "accepted",
            ActivityType.AI_PROPOSAL_REGENERATED: "regenerated",
            ActivityType.AI_PROPOSAL_DISMISSED: "dismissed",
        }[activity_type]

        if proposal_type.strip().lower() == "data model":
            return f"{actor_name} {action} an AI data model proposal"

        if proposal_type.strip().lower() == "specification":
            return f"{actor_name} {action} an AI specification proposal"

        return (
            f"{actor_name} {action} an AI {proposal_type} proposal "
            f"for '{data_model}'"
        )

    if activity_type == ActivityType.USER_SIGNED_IN:
        return f"{actor_name} signed in to FORGE"

    return activity.description
