"""Backward-compatible JSON mappings from typed domain/application models."""

from dataclasses import asdict

from ..domain.archive import ArchiveInventory
from ..domain.cleaning import FilteredRowsSummary, RemovedColumn
from ..domain.schema import DetectedSchema


def archive_inventory_mapping(inventory: ArchiveInventory) -> dict[str, object]:
    """Return the established archive inventory JSON shape."""
    all_members = [
        {
            "name": member.name,
            "is_directory": member.is_directory,
            "uncompressed_size": member.uncompressed_size,
            "compressed_size": member.compressed_size,
            "crc": member.crc,
        }
        for member in inventory.members
    ]
    csv_members = [
        {
            **asdict(member),
            "columns": list(member.columns),
            "column_count": member.column_count,
        }
        for member in inventory.csv_members
    ]
    ignored_members = [
        {"name": member.name, "reason": member.ignored_reason}
        for member in inventory.ignored_members
    ]
    return {
        "archive_path": inventory.archive_path,
        "archive_size": inventory.archive_size,
        "member_count": len(inventory.members),
        "csv_member_count": len(inventory.csv_members),
        "all_members": all_members,
        "csv_members": csv_members,
        "ignored_members": ignored_members,
    }


def removed_column_mapping(column: RemovedColumn) -> dict[str, object]:
    """Return established output names for one typed removal record."""
    return {
        "name": column.name,
        "reason": column.reason,
        "dtype": column.dtype,
        "unique_values": column.unique_count,
        "missing_values": column.missing_count,
        "missing_percentage": column.missing_percentage,
    }


def filtered_rows_mapping(summary: FilteredRowsSummary) -> dict[str, object]:
    """Return the established filtered-row summary JSON shape."""
    return {
        "initial_rows": summary.initial_rows,
        "final_rows": summary.final_rows,
        "total_filtered_rows": summary.total_filtered_rows,
        "by_reason": summary.by_reason,
        "invalid_type_conversions": summary.invalid_type_conversions,
        "mixed_numeric_columns_detected": summary.mixed_numeric_columns,
        "infinite_values_replaced": summary.infinite_values_replaced,
    }


def detected_schema_mapping(
    detected_schema: DetectedSchema,
    source_schema: DetectedSchema,
    comparison: dict[str, object],
) -> dict[str, object]:
    """Return selected schema fields and multi-member comparison evidence."""
    return {
        "selected_schema": detected_schema.semantic_mapping(),
        "selected_original_columns": list(source_schema.original_columns),
        "comparison": comparison,
    }
