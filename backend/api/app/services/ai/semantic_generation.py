"""AI Semantic Value Generation

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements semantic value generation used by the FORGE AI service.

Responsibilities:
-----------------
- Generate semantic values using continuous deficit reconciliation.
- Calculate and adapt semantic generation batch sizes.
- Manage retries and stalled provider calls.
- Publish call-completion and progress information through callbacks."""

from math import ceil
from typing import Callable

from app.constants.specification_vocabulary import (
    SEMANTIC_MODE_UNIQUE,
    SEMANTIC_MODE_VOCABULARY,
)


def generate_semantic_values(
    self,
    description: str,
    mode: str,
    count: int,
    exclude_values: list[str] | None = None,
    on_call_completed: Callable[[int, int, float, bool], None] | None = None,
    on_progress: Callable[[dict[str, int | float | bool | str]], None] | None = None,
    before_semantic_call: Callable[[], None] | None = None,
) -> list[str]:
    """Generate semantic values using continuous deficit reconciliation."""

    normalized_mode = mode.strip().upper()

    if normalized_mode == SEMANTIC_MODE_VOCABULARY:
        return self._provider.generate_semantic_values(
            description=description,
            mode=mode,
            count=count,
            exclude_values=exclude_values,
            on_call_completed=on_call_completed,
            on_progress=on_progress,
        )

    if normalized_mode != SEMANTIC_MODE_UNIQUE:
        raise ValueError("Semantic generation mode must be UNIQUE or VOCABULARY.")

    if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
        raise ValueError("Semantic generation count must be greater than zero.")

    collected_values: list[str] = []
    collected_set: set[str] = set()

    excluded_values = [
        value.strip()
        for value in (exclude_values or [])
        if isinstance(value, str) and value.strip()
    ]
    excluded_set = {value.casefold() for value in excluded_values}

    # Store the observed number of newly accepted values per call.
    # The rolling window responds to changing model yield.
    recent_yields: list[int] = []
    calls_completed = 0
    consecutive_stalled_calls = 0
    next_request_size = self._semantic_batch_size

    while len(collected_values) < count:
        remaining_before_call = count - len(collected_values)
        requested_count = min(
            self._semantic_max_adaptive_batch_size,
            max(1, next_request_size),
        )

        call_started = False
        provider_progress: dict[str, int | float | bool | str] = {}

        def publish_progress(
            progress: dict[str, int | float | bool | str],
        ) -> None:
            nonlocal call_started, provider_progress

            provider_progress = dict(progress)
            status = progress.get("status")

            if status == "STARTED":
                call_started = True
                enriched = dict(progress)
                enriched["attempt_number"] = calls_completed + 1
                enriched["calls_completed"] = calls_completed
                enriched["requested_count"] = requested_count
                enriched["total_count"] = count
                enriched["total_unique_count"] = len(collected_values)
                enriched["remaining_count"] = remaining_before_call
                enriched["estimated_calls_remaining"] = (
                    self._estimate_remaining_calls(
                        remaining_before_call,
                        recent_yields,
                    )
                )
                enriched["estimated_total_calls"] = (
                    calls_completed
                    + enriched["estimated_calls_remaining"]
                )
                enriched["is_estimate"] = True
                enriched["refill"] = calls_completed > 0

                if on_progress is not None:
                    on_progress(enriched)
                return

            if status == "COMPLETED":
                local_new = int(progress.get("new_unique_count", 0))
                estimated_total = min(
                    count,
                    len(collected_values) + local_new,
                )
                enriched = dict(progress)
                enriched["attempt_number"] = calls_completed + 1
                enriched["calls_completed"] = calls_completed + 1
                enriched["requested_count"] = requested_count
                enriched["total_count"] = count
                enriched["total_unique_count"] = estimated_total
                enriched["remaining_count"] = max(
                    0,
                    count - estimated_total,
                )
                enriched["estimated_calls_remaining"] = (
                    self._estimate_remaining_calls(
                        max(0, count - estimated_total),
                        [*recent_yields, local_new][-self._semantic_yield_window:],
                    )
                )
                enriched["estimated_total_calls"] = (
                    calls_completed + 1
                    + enriched["estimated_calls_remaining"]
                )
                enriched["is_estimate"] = True
                enriched["refill"] = calls_completed > 0

                if on_progress is not None:
                    on_progress(enriched)
                return

            enriched = dict(progress)
            enriched["attempt_number"] = calls_completed
            enriched["calls_completed"] = calls_completed
            enriched["total_count"] = count
            enriched["total_unique_count"] = len(collected_values)
            enriched["remaining_count"] = remaining_before_call
            if on_progress is not None:
                on_progress(enriched)

        def record_call(
            requested: int,
            returned: int,
            elapsed: float,
            refill: bool,
        ) -> None:
            if on_call_completed is not None:
                on_call_completed(
                    requested,
                    returned,
                    elapsed,
                    refill or calls_completed > 0,
                )

        if before_semantic_call is not None:
            before_semantic_call()

        round_exclusions = [*excluded_values, *collected_values]

        # The provider must execute exactly one Ollama request here.
        batch_values = self._provider.generate_semantic_values_once(
            description=description,
            mode=SEMANTIC_MODE_UNIQUE,
            count=requested_count,
            exclude_values=round_exclusions,
            on_call_completed=record_call,
            on_progress=publish_progress,
        )

        if not isinstance(batch_values, list):
            raise RuntimeError(
                "Semantic provider returned an invalid result; expected a list."
            )

        newly_accepted = 0
        for value in batch_values:
            if not isinstance(value, str) or not value.strip():
                raise RuntimeError(
                    "Semantic provider returned an invalid value; "
                    "expected a non-empty string."
                )

            normalized_value = value.strip()
            comparison_value = normalized_value.casefold()

            if comparison_value in excluded_set or comparison_value in collected_set:
                continue

            collected_set.add(comparison_value)
            collected_values.append(normalized_value)
            newly_accepted += 1

            if len(collected_values) >= count:
                break

        calls_completed += 1

        if newly_accepted == 0:
            consecutive_stalled_calls += 1
        else:
            consecutive_stalled_calls = 0

        recent_yields.append(newly_accepted)
        recent_yields = recent_yields[-self._semantic_yield_window:]

        if len(collected_values) >= count:
            break

        remaining = count - len(collected_values)
        average_yield = sum(recent_yields) / len(recent_yields)

        # Adapt the next batch to the observed fraction of useful values.
        # This is a batch-size control, not an execution ceiling.
        observed_ratio = newly_accepted / max(1, requested_count)
        if observed_ratio > 0:
            adaptive_size = ceil(
                self._semantic_batch_size / observed_ratio
            )
            next_request_size = min(
                self._semantic_max_adaptive_batch_size,
                max(self._semantic_batch_size, adaptive_size),
            )
        else:
            next_request_size = self._semantic_max_adaptive_batch_size

        estimated_calls = self._estimate_remaining_calls(
            remaining,
            recent_yields,
        )

        print(
            "[SEMANTIC-RECONCILIATION] "
            f"call={calls_completed} "
            f"requested={requested_count} "
            f"new_unique={newly_accepted} "
            f"average_yield_per_call={average_yield:.2f} "
            f"remaining={remaining}/{count} "
            f"estimated_calls_remaining={estimated_calls} "
            f"next_batch={next_request_size} "
            f"stalled_calls={consecutive_stalled_calls}",
            flush=True,
        )

        if consecutive_stalled_calls >= self._semantic_max_stalled_calls:
            raise RuntimeError(
                "FORGE AI semantic generation stalled: "
                f"{consecutive_stalled_calls} consecutive calls "
                f"produced no new unique values. "
                f"Requested {count}, collected {len(collected_values)}, "
                f"missing {remaining}, calls completed {calls_completed}."
            )

    return collected_values[:count]
