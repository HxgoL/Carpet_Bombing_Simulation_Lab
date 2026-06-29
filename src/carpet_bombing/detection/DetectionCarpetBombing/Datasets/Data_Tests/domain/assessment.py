"""Typed explained outcome of dataset relevance assessment."""

from dataclasses import dataclass

from .status import RelevanceStatus


@dataclass(frozen=True, slots=True)
class RelevanceAssessment:
    """Status accompanied by evidence, limitations, bias, and next checks."""

    status: RelevanceStatus
    favorable_evidence: list[str]
    limitations: list[str]
    missing_columns: list[str]
    sampling_bias_risks: list[str]
    recommended_next_checks: list[str]
    conclusion: str
