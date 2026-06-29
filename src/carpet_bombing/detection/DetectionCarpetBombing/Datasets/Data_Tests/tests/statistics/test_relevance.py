"""Unit test for the explained relevance decision policy."""

from ...domain.schema import DetectedSchema
from ...domain.status import RelevanceStatus, SamplingStrategy
from ...statistics.relevance import RelevanceInputs, assess_relevance


def test_relevance_requires_core_columns_but_never_invents_a_label() -> None:
    """Core network/time evidence yields a qualified further-analysis status."""
    schema = DetectedSchema(
        original_columns=("Timestamp", "Source IP", "Destination IP"),
        timestamp="Timestamp",
        source_ip="Source IP",
        destination_ip="Destination IP",
    )
    inputs = RelevanceInputs(
        general={"quasi_constant_columns_after": [], "column_quality_after": {}},
        temporal={"coverage_seconds": 60.0},
        network={"unique_source_ip": 2, "unique_destination_ip": 4},
        carpet={"windows": {"1s": {}}},
        sample_size=1000,
        sampling_strategy=SamplingStrategy.CHRONOLOGICAL_WINDOW,
        excessive_missing_ratio=0.5,
        minimum_coverage_seconds=10.0,
    )
    assessment = assess_relevance(schema, inputs)
    assert assessment.status is RelevanceStatus.PERTINENT_FOR_FURTHER_ANALYSIS
    assert "carpet bombing" in assessment.conclusion
