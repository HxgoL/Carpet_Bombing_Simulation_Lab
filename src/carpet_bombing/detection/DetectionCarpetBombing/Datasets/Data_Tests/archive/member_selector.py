"""Unambiguous selection of inspected CSV members by path or basename."""

from pathlib import PurePosixPath
from collections.abc import Sequence

from ..domain.archive import CsvMemberMetadata
from ..domain.errors import NoCsvMemberFoundError


def select_csv_members(
    members: Sequence[CsvMemberMetadata], requested_member: str | None
) -> tuple[CsvMemberMetadata, ...]:
    """Return all members or one exact/unambiguous requested CSV member."""
    if requested_member is None:
        return tuple(members)
    exact = tuple(member for member in members if member.name == requested_member)
    if exact:
        return exact
    by_basename = tuple(
        member
        for member in members
        if PurePosixPath(member.name).name == requested_member
    )
    if len(by_basename) == 1:
        return by_basename
    available = ", ".join(member.name for member in members)
    raise NoCsvMemberFoundError(
        f"CSV member '{requested_member}' not found unambiguously. Available: {available}"
    )
