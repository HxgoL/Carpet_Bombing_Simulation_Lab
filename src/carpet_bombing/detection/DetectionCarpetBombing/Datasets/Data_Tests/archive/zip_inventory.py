"""Read-only validation and central-directory inventory for dataset ZIP files."""

from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile, is_zipfile

from ..domain.archive import ArchiveMember
from ..domain.errors import InvalidDatasetArchiveError, NoCsvMemberFoundError


def _ignore_reason(name: str, is_directory: bool) -> str | None:
    """Return why a member is not an analyzable CSV, or ``None``."""
    base_name = PurePosixPath(name).name
    if is_directory:
        return "directory"
    if base_name.startswith((".", "~")) or "~lock" in base_name.casefold():
        return "temporary_or_lock_file"
    if not base_name.casefold().endswith(".csv"):
        return "not_a_csv"
    return None


def inspect_zip_members(archive_path: Path) -> tuple[ArchiveMember, ...]:
    """Validate a ZIP and return every member with an explicit ignore reason."""
    if not archive_path.is_file():
        raise InvalidDatasetArchiveError(f"Dataset archive not found: {archive_path}")
    if not is_zipfile(archive_path):
        raise InvalidDatasetArchiveError(
            f"Input is not a valid ZIP archive: {archive_path}"
        )
    try:
        with ZipFile(archive_path, mode="r") as archive:
            members = tuple(
                ArchiveMember(
                    name=entry.filename,
                    is_directory=entry.is_dir(),
                    uncompressed_size=entry.file_size,
                    compressed_size=entry.compress_size,
                    crc=entry.CRC,
                    ignored_reason=_ignore_reason(entry.filename, entry.is_dir()),
                )
                for entry in archive.infolist()
            )
    except BadZipFile as exc:
        raise InvalidDatasetArchiveError(
            f"Invalid or corrupted ZIP archive: {archive_path}"
        ) from exc
    if not any(member.ignored_reason is None for member in members):
        raise NoCsvMemberFoundError(f"No usable CSV member found in {archive_path}")
    return members
