"""Typed values consumed only by sample-selection services."""

from dataclasses import dataclass

from ..domain.status import SamplingStrategy


@dataclass(frozen=True, slots=True)
class SamplingOptions:
    """Limits and deterministic seed shared by the sampling strategies."""

    strategy: SamplingStrategy
    sample_size: int
    candidate_factor: int
    chunk_size: int
    random_state: int
