"""Explained carpet-bombing dataset relevance decision from computed facts."""

from dataclasses import dataclass

from ..domain.assessment import RelevanceAssessment
from ..domain.schema import DetectedSchema
from ..domain.status import RelevanceStatus, SamplingStrategy


@dataclass(frozen=True, slots=True)
class RelevanceInputs:
    """Computed sections and limits needed by the relevance policy."""

    general: dict[str, object]
    temporal: dict[str, object]
    network: dict[str, object]
    carpet: dict[str, object]
    sample_size: int
    sampling_strategy: SamplingStrategy
    excessive_missing_ratio: float
    minimum_coverage_seconds: float


def _schema_evidence(
    detected_schema: DetectedSchema,
) -> tuple[list[str], list[str]]:
    """Return favorable detections and missing core semantic roles."""
    favorable: list[str] = []
    missing: list[str] = []
    for role in (
        "timestamp",
        "source_ip",
        "destination_ip",
        "source_port",
        "destination_port",
        "label",
    ):
        column = getattr(detected_schema, role)
        if column:
            favorable.append(f"Detected {role}: {column}")
        else:
            missing.append(role)
    return favorable, missing


def _quality_limits(inputs: RelevanceInputs) -> list[str]:
    """Return missingness, quasi-constant, sampling, and semantic limitations."""
    limits: list[str] = []
    quasi_constants = inputs.general.get("quasi_constant_columns_after", [])
    if quasi_constants:
        limits.append(
            f"{len(quasi_constants)} retained columns are quasi-constant in the sample"
        )
    high_missing = [
        column
        for column, quality in inputs.general["column_quality_after"].items()
        if quality["missing_percentage"] >= inputs.excessive_missing_ratio * 100.0
    ]
    if high_missing:
        limits.append("High missingness remains in: " + ", ".join(high_missing[:10]))
    limits.extend(
        [
            f"Only {inputs.sample_size} rows were analyzed; aggregate patterns require a larger run",
            f"Sampling strategy '{inputs.sampling_strategy.value}' introduces its documented bias",
            "CICDDoS labels identify DDoS families, not carpet-bombing behavior",
            "Descriptive dispersion indicators are observations, not attack proof",
        ]
    )
    return limits


def _add_network_evidence(
    favorable: list[str],
    limits: list[str],
    unique_sources: int,
    unique_destinations: int,
    has_carpet_windows: bool,
) -> None:
    """Append endpoint-diversity and feature-availability evidence."""
    if unique_sources > 1:
        favorable.append(f"Multiple sources are represented ({unique_sources})")
    else:
        limits.append("The sample does not contain multiple source IPs")
    if unique_destinations > 1:
        favorable.append(
            f"Destination dispersion is observable ({unique_destinations} destinations)"
        )
    else:
        limits.append("The sample does not show destination dispersion")
    if has_carpet_windows:
        favorable.append(
            "Configured time windows and fan-out/fan-in features were built"
        )
    else:
        limits.append("No carpet-bombing feature windows were available")


def assess_relevance(
    detected_schema: DetectedSchema, inputs: RelevanceInputs
) -> RelevanceAssessment:
    """Return an explained status without inventing a carpet-bombing label."""
    favorable, missing = _schema_evidence(detected_schema)
    limits = _quality_limits(inputs)
    coverage = float(inputs.temporal.get("coverage_seconds", 0.0) or 0.0)
    if coverage >= inputs.minimum_coverage_seconds:
        favorable.append(f"Temporal coverage is {coverage:.6g} seconds")
    else:
        limits.append(
            f"Temporal coverage ({coverage:.6g}s) is below the exploratory minimum "
            f"of {inputs.minimum_coverage_seconds:g}s"
        )
    unique_sources = int(inputs.network.get("unique_source_ip", 0) or 0)
    unique_destinations = int(inputs.network.get("unique_destination_ip", 0) or 0)
    carpet_windows = inputs.carpet.get("windows", {})
    _add_network_evidence(
        favorable,
        limits,
        unique_sources,
        unique_destinations,
        bool(carpet_windows),
    )
    core_available = all(
        (detected_schema.timestamp, detected_schema.source_ip, detected_schema.destination_ip)
    )
    if not core_available:
        status = RelevanceStatus.INSUFFICIENT_INFORMATION
    elif unique_destinations > 1 and carpet_windows and coverage > 0:
        status = RelevanceStatus.PERTINENT_FOR_FURTHER_ANALYSIS
    else:
        status = RelevanceStatus.PARTIALLY_RELEVANT
    bias = (
        "chronological_window favors temporal continuity over label balance"
        if inputs.sampling_strategy is SamplingStrategy.CHRONOLOGICAL_WINDOW
        else "stratified sampling preserves labels but breaks temporal continuity"
    )
    return RelevanceAssessment(
        status=status,
        favorable_evidence=favorable,
        limitations=limits,
        missing_columns=missing,
        sampling_bias_risks=[bias],
        recommended_next_checks=[
            "Repeat window analysis on larger consecutive periods per attack family",
            "Compare BENIGN and attack windows with identical temporal coverage",
            "Validate whether many destination IPs represent intended carpet-bombing targets",
            "Test threshold sensitivity instead of treating exploratory cutoffs as labels",
            "Check repeated dispersion patterns across all seven source CSV files",
        ],
        conclusion=(
            "The archive contains the temporal, endpoint, port, volume and label fields "
            "needed to continue a carpet-bombing feasibility study. The sample can expose "
            "target dispersion and aggregate-versus-per-destination behavior, but it cannot "
            "establish that a CICDDoS attack is carpet bombing. Larger class-comparable "
            "windows and validation of destination semantics remain necessary."
        ),
    )
