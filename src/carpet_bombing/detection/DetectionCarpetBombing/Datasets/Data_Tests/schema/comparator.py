"""Compatibility comparison for multiple detected CSV schemas."""

from collections.abc import Mapping

from ..domain.schema import DetectedSchema


def compare_schemas(schemas: Mapping[str, DetectedSchema]) -> dict[str, object]:
    """Report header membership/order and semantic mappings by member."""
    if not schemas:
        return {"compatible": False, "reference": None, "members": {}}
    reference_name = next(iter(schemas))
    reference = schemas[reference_name]
    reference_set = set(reference.original_columns)
    members: dict[str, object] = {}
    for name, schema in schemas.items():
        current_set = set(schema.original_columns)
        members[name] = {
            "same_order": schema.original_columns == reference.original_columns,
            "missing_columns": sorted(reference_set - current_set),
            "extra_columns": sorted(current_set - reference_set),
            "semantic_mapping": schema.semantic_mapping(),
        }
    compatible = all(
        not item["missing_columns"] and not item["extra_columns"]
        for item in members.values()
    )
    return {"compatible": compatible, "reference": reference_name, "members": members}


def compatible_schema_names(
    schemas: Mapping[str, DetectedSchema], reference_name: str
) -> tuple[str, ...]:
    """Return members whose stripped column sets match the reference schema."""
    reference_columns = set(schemas[reference_name].original_columns)
    return tuple(
        name
        for name, schema in schemas.items()
        if set(schema.original_columns) == reference_columns
    )
