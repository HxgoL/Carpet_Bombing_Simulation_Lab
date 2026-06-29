"""Command-line syntax for the CICDDoS2019 analysis application."""

import argparse
from pathlib import Path

from ..domain.status import SamplingStrategy


def build_argument_parser() -> argparse.ArgumentParser:
    """Return the backward-compatible CLI parser without business logic."""
    parser = argparse.ArgumentParser(
        description="Inspect and analyze a bounded CICDDoS2019 ZIP sample."
    )
    parser.add_argument("--input", type=Path, help="Path to the source ZIP archive")
    parser.add_argument("--output-dir", type=Path, help="Artifact output directory")
    parser.add_argument("--sample-size", type=int, help="Maximum sample row count")
    parser.add_argument(
        "--sample-strategy",
        choices=tuple(strategy.value for strategy in SamplingStrategy),
        help="Deterministic sampling strategy",
    )
    parser.add_argument("--random-state", type=int, help="Stratified sample seed")
    parser.add_argument(
        "--window-sizes",
        nargs="+",
        help="Explicit pandas windows, for example 1s 10s 1min",
    )
    parser.add_argument(
        "--csv-member", help="Exact member path or unique CSV basename"
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    return parser
