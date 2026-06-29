"""Bounded text encoding and delimiter detection for CSV byte prefixes."""

import csv


def detect_encoding(raw_prefix: bytes) -> str:
    """Return the first supported encoding able to decode a CSV prefix."""
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            raw_prefix.decode(encoding)
            return encoding
        except UnicodeDecodeError:
            continue
    raise UnicodeError("Unable to detect CSV encoding from member header")


def detect_delimiter(raw_prefix: bytes, encoding: str) -> str:
    """Return a delimiter detected from the header and first data lines."""
    text = raw_prefix.decode(encoding)
    sample = "\n".join(text.splitlines()[:10])
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error as exc:
        raise ValueError("Unable to detect CSV delimiter") from exc
