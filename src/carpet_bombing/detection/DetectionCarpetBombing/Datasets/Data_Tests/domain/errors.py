"""Explicit blocking errors surfaced by the application to the CLI."""


class DdosAnalysisError(Exception):
    """Base class for expected analysis failures."""


class InvalidDatasetArchiveError(DdosAnalysisError):
    """Raised when the input is missing, invalid, or corrupted."""


class NoCsvMemberFoundError(DdosAnalysisError):
    """Raised when no requested or usable CSV member exists."""


class SchemaDetectionError(DdosAnalysisError):
    """Raised when compatible semantic fields cannot be detected."""


class MissingTimestampColumnError(SchemaDetectionError):
    """Raised when temporal processing has no usable timestamp."""


class UnsupportedSamplingStrategyError(DdosAnalysisError):
    """Raised for a sampling strategy outside the closed supported set."""
