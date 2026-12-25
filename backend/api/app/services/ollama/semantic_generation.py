"""
semantic_generation.py

Author:
-------
Ranjoy Sen

Purpose:
--------
Implements semantic STRING generation for the Ollama AI provider.

Responsibilities:
------------------
- Orchestrate semantic generation attempts.
- Manage retry budgets and adaptive batch sizing.
- Track unique values and generation progress.
- Preserve existing callback and partial-result behaviour.
"""

from typing import Callable

from app.constants.specification_vocabulary import SEMANTIC_MODE_UNIQUE

from app.services.ollama.semantic_generation_support import (
    accept_semantic_values,
    build_semantic_generation_payload,
    calculate_next_semantic_batch_size,
    prepare_semantic_generation,
)


class SemanticGenerationMixin:
    """Provides semantic generation capabilities to OllamaAIProvider."""

    def generate_semantic_values(
        self,
        description: str,
        mode: str,
        count: int,
        exclude_values: list[str] | None = None,
        on_call_completed: Callable[[int, int, float, bool], None] | None = None,
        on_progress: Callable[[dict[str, int | float | bool | str]], None] | None = None,
        attempt_limit: int | None = None,
        request_size: int | None = None,
    ) -> list[str]:
        """Generate semantic STRING values for production generation."""

        (
            normalized_description,
            normalized_mode,
            excluded_values,
            next_request_size,
            max_attempts,
            semantic_request_batch_size,
            maximum_adaptive_batch_size,
        ) = prepare_semantic_generation(
            description,
            mode,
            count,
            exclude_values,
            attempt_limit,
            request_size,
        )

        collected_values: list[str] = []
        collected_set = {
            value.casefold() for value in excluded_values
        }

        adaptive_generation_threshold = 100
        attempt_count = 0

        while len(collected_values) < count:
            if attempt_count >= max_attempts:
                if normalized_mode == SEMANTIC_MODE_UNIQUE:
                    if on_progress is not None:
                        on_progress({
                            "status": "PARTIAL",
                            "attempt_number": attempt_count,
                            "max_attempts": max_attempts,
                            "requested_count": count,
                            "total_count": count,
                            "total_unique_count": len(collected_values),
                            "remaining_count": count - len(collected_values),
                            "refill": True,
                        })

                    print(
                        "[SEMANTIC-VALUES] "
                        f"mode={normalized_mode} "
                        f"status=PARTIAL "
                        f"attempts={attempt_count}/{max_attempts} "
                        f"requested={count} "
                        f"collected={len(collected_values)} "
                        f"remaining={count - len(collected_values)}",
                        flush=True,
                    )

                    return collected_values[:count]

                raise RuntimeError(
                    "FORGE AI could not produce enough distinct semantic values "
                    f"after {max_attempts} attempts: requested {count}, "
                    f"collected {len(collected_values)}."
                )

            attempt_count += 1
            remaining = count - len(collected_values)
            requested_count = min(
                remaining,
                next_request_size,
            )

            if on_progress is not None:
                on_progress({
                    "status": "STARTED",
                    "attempt_number": attempt_count,
                    "max_attempts": max_attempts,
                    "requested_count": requested_count,
                    "total_count": count,
                    "total_unique_count": len(collected_values),
                    "refill": attempt_count > 1,
                })

            request_payload = build_semantic_generation_payload(
                model=self._model,
                thinking_level=self._thinking_level,
                keep_alive=self._keep_alive,
                temperature=self._temperature,
                top_p=self._top_p,
                top_k=self._top_k,
                normalized_mode=normalized_mode,
                description=normalized_description,
                requested_count=requested_count,
                excluded_values=excluded_values,
                collected_values=collected_values,
            )

            values, ollama_elapsed_seconds = self._request_semantic_values(
                request_payload,
            )

            duplicate_count, newly_accepted = accept_semantic_values(
                values,
                collected_values,
                collected_set,
                count,
            )

            # Estimate the effective yield against the requested count.
            # A low yield means the next call needs to over-sample to
            # compensate for duplicates or model underproduction.
            effective_yield = min(
                1.0,
                newly_accepted / requested_count,
            )

            next_request_size = calculate_next_semantic_batch_size(
                normalized_mode,
                count,
                effective_yield,
                semantic_request_batch_size,
                maximum_adaptive_batch_size,
                adaptive_generation_threshold,
            )

            if on_call_completed is not None:
                on_call_completed(
                    requested_count,
                    len(values),
                    ollama_elapsed_seconds,
                    attempt_count > 1,
                )

            if on_progress is not None:
                on_progress({
                    "status": "COMPLETED",
                    "attempt_number": attempt_count,
                    "max_attempts": max_attempts,
                    "requested_count": requested_count,
                    "returned_count": len(values),
                    "new_unique_count": newly_accepted,
                    "duplicate_count": duplicate_count,
                    "total_count": count,
                    "total_unique_count": len(collected_values),
                    "elapsed_seconds": ollama_elapsed_seconds,
                    "effective_yield": round(effective_yield, 4),
                    "next_requested_count": min(
                        count - len(collected_values),
                        next_request_size,
                    ),
                    "refill": attempt_count > 1,
                })

            print(
                "[SEMANTIC-VALUES] "
                f"mode={normalized_mode} "
                f"attempt={attempt_count}/{max_attempts} "
                f"requested={requested_count} "
                f"raw_returned={len(values)} "
                f"new_unique={newly_accepted} "
                f"duplicates={duplicate_count} "
                f"yield={effective_yield:.3f} "
                f"next_batch={min(count - len(collected_values), next_request_size)} "
                f"total_unique={len(collected_values)}/{count}"
            )

        normalized_values = collected_values[:count]

        return normalized_values

    def generate_semantic_values_once(
        self,
        description: str,
        mode: str,
        count: int,
        exclude_values: list[str] | None = None,
        on_call_completed: Callable[[int, int, float, bool], None] | None = None,
        on_progress: Callable[[dict[str, int | float | bool | str]], None] | None = None,
    ) -> list[str]:
        """Generate one bounded batch and return its accepted values."""

        return self.generate_semantic_values(
            description=description,
            mode=mode,
            count=count,
            exclude_values=exclude_values,
            on_call_completed=on_call_completed,
            on_progress=on_progress,
            attempt_limit=1,
            request_size=count,
        )
