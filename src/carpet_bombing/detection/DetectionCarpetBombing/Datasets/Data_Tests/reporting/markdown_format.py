"""Minimal Markdown table and bullet formatting without optional dependencies."""

from collections.abc import Mapping, Sequence

from .json_serializer import to_jsonable


def markdown_table(rows: Sequence[Mapping[str, object]]) -> str:
    """Return a compact table or an explicit unavailable marker."""
    if not rows:
        return "_Indisponible._"
    columns = list(rows[0].keys())
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        cells = [
            str(to_jsonable(row.get(column, ""))).replace("|", "\\|").replace("\n", " ")
            for column in columns
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def bullet_list(items: Sequence[object]) -> str:
    """Return Markdown bullets or an explicit empty marker."""
    return "\n".join(f"- {item}" for item in items) if items else "- Aucun element."
