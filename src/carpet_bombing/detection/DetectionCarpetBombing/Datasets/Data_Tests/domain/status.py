"""Closed domain values for sampling and relevance decisions."""

from enum import StrEnum


class SamplingStrategy(StrEnum):
    """Supported deterministic sample-selection strategies."""

    CHRONOLOGICAL_WINDOW = "chronological_window"
    STRATIFIED = "stratified"


class RelevanceStatus(StrEnum):
    """Explained outcomes of the carpet-bombing feasibility assessment."""

    PERTINENT_FOR_FURTHER_ANALYSIS = "PERTINENT_FOR_FURTHER_ANALYSIS"
    PARTIALLY_RELEVANT = "PARTIALLY_RELEVANT"
    INSUFFICIENT_INFORMATION = "INSUFFICIENT_INFORMATION"
    NOT_RELEVANT_FOR_CARPET_BOMBING_ANALYSIS = (
        "NOT_RELEVANT_FOR_CARPET_BOMBING_ANALYSIS"
    )
