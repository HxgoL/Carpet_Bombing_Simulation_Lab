"""Column-name comparison normalization without renaming source data."""

import re
import unicodedata


def normalize_column_key(name: str) -> str:
    """Return an accent-, case-, whitespace-, and punctuation-insensitive key."""
    ascii_name = unicodedata.normalize("NFKD", str(name)).encode(
        "ascii", "ignore"
    ).decode("ascii")
    return re.sub(r"[^a-z0-9]+", "", ascii_name.casefold())
