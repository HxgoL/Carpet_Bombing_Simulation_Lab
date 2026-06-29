"""Readable assembly of independent statistical families."""

from .carpet import carpet_bombing_statistics
from .general import general_statistics
from .labels import label_statistics
from .models import AnalysisStatistics, StatisticsContext, StatisticsOptions
from .network import network_statistics
from .primitives import top_counts
from .relevance import RelevanceInputs, assess_relevance
from .temporal import temporal_statistics
from ..domain.status import SamplingStrategy


def collect_statistics(
    context: StatisticsContext, options: StatisticsOptions
) -> AnalysisStatistics:
    """Compute each statistical section and combine the typed final result."""
    general = general_statistics(
        context.raw_sample,
        context.cleaning,
        options.quasi_constant_ratio,
        options.max_correlation_columns,
    )
    temporal = temporal_statistics(
        context.time_series,
        context.detected_schema,
        context.cleaning,
        options.top_n,
    )
    network = network_statistics(
        context.cleaning.dataframe, context.detected_schema, options.top_n
    )
    labels = label_statistics(
        context.cleaning.dataframe,
        context.detected_schema,
        context.archive_inventory,
    )
    carpet = carpet_bombing_statistics(
        context.carpet_features,
        high_destination_count=options.high_destination_count,
        high_flow_count=options.high_aggregate_flow_count,
        low_mean_per_destination=options.low_mean_flows_per_destination,
    )
    relevance_inputs = RelevanceInputs(
        general=general,
        temporal=temporal,
        network=network,
        carpet=carpet,
        sample_size=len(context.raw_sample),
        sampling_strategy=SamplingStrategy(context.sampling_metadata["strategy"]),
        excessive_missing_ratio=options.excessive_missing_ratio,
        minimum_coverage_seconds=options.minimum_coverage_seconds,
    )
    assessment = assess_relevance(context.detected_schema, relevance_inputs)
    rows_per_file = top_counts(
        context.raw_sample["__source_file"], len(context.archive_inventory.csv_members)
    )
    return AnalysisStatistics(
        source_files=list(context.sampling_metadata["selected_members"]),
        rows_per_file_in_sample=rows_per_file,
        sampling=context.sampling_metadata,
        general=general,
        temporal=temporal,
        network=network,
        labels=labels,
        carpet_bombing=carpet,
        relevance_assessment=assessment,
    )
