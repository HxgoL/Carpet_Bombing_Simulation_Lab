"""CLI boundary configuring logs, invoking the use case, and mapping failures."""

from collections.abc import Sequence
import logging

from ..application.analysis_pipeline import AnalysisPipeline
from ..configuration.analysis_settings import AnalysisSettings
from ..domain.errors import DdosAnalysisError
from .argument_parser import build_argument_parser

LOGGER = logging.getLogger("ddos_analysis")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return zero on success or non-zero on blocking errors."""
    args = build_argument_parser().parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    try:
        settings = AnalysisSettings().with_overrides(
            archive_path=args.input,
            output_dir=args.output_dir,
            sample_size=args.sample_size,
            sample_strategy=args.sample_strategy,
            random_state=args.random_state,
            window_sizes=tuple(args.window_sizes) if args.window_sizes else None,
        )
        analysis = AnalysisPipeline(settings).run(args.csv_member)
        LOGGER.info("%s", analysis.statistics.relevance_assessment.conclusion)
        return 0
    except (DdosAnalysisError, ValueError, OSError) as exc:
        LOGGER.error("Analysis failed: %s", exc)
        return 2
    except Exception:
        LOGGER.exception("Unexpected analysis failure")
        return 3
