"""Normalisation des colonnes CSV/Excel.

But:
- transformer une ligne brute de dataset en PacketRecord.
- accepter plusieurs noms de colonnes courants.

Idee:
- les datasets CICDDoS et exports Wireshark n'ont pas toujours les memes noms.
- on normalise les noms de colonnes avant resolution.

Contient:
- alias de colonnes.
- row_to_record().
- parseurs timestamp, protocol, ports, length, label.
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Iterable

from ...domain.addressing import normalize_ip
from ...domain.models import PacketRecord, ProtocolName

COLUMN_ALIASES = {
    "timestamp": {"timestamp", "time", "flowstarttime", "starttime"},
    "src_ip": {"ipsrc", "srcip", "sourceip", "sourceaddress"},
    "dst_ip": {"ipdst", "dstip", "destinationip", "destinationaddress", "destip"},
    "protocol": {"protocol", "proto"},
    "src_port": {"portsrc", "srcport", "sourceport", "sport"},
    "dst_port": {"portdst", "dstport", "destinationport", "dport"},
    "length": {
        "length",
        "len",
        "packetlength",
        "totallength",
        "iplen",
        "totallengthoffwdpackets",
        "totallengthofbwdpackets",
        "packetlengthmean",
        "averagepacketsize",
        "maxpacketlength",
        "minpacketlength",
    },
    "label": {"label", "class", "attacklabel"},
}


def row_to_record(row: dict[str, Any]) -> PacketRecord:
    resolver = _build_resolver(row.keys())

    return PacketRecord(
        timestamp=_parse_timestamp(_get(row, resolver, "timestamp")),
        src_ip=normalize_ip(_get(row, resolver, "src_ip")),
        dst_ip=normalize_ip(_get(row, resolver, "dst_ip")),
        protocol=_parse_protocol(_get(row, resolver, "protocol")),
        src_port=_parse_int(_get(row, resolver, "src_port")),
        dst_port=_parse_int(_get(row, resolver, "dst_port")),
        length=_parse_int(_get(row, resolver, "length")),
        label=_parse_label(_get(row, resolver, "label")),
    )


def _build_resolver(columns: Iterable[str]) -> dict[str, str]:
    normalized_columns = {
        _normalize_column(column): column
        for column in columns
    }

    resolver: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            column = normalized_columns.get(_normalize_column(alias))
            if column is not None:
                resolver[canonical] = column
                break

    return resolver


def _normalize_column(value: str) -> str:
    return "".join(char for char in value.lower().strip() if char.isalnum())


def _get(row: dict[str, Any], resolver: dict[str, str], name: str) -> Any:
    column = resolver.get(name)
    if column is None:
        return None
    return row.get(column)


def _parse_protocol(value: Any) -> ProtocolName | None:
    if _is_empty(value):
        return None

    text = str(value).strip().lower()
    if text in {"6", "6.0", "tcp"}:
        return "tcp"
    if text in {"17", "17.0", "udp"}:
        return "udp"
    if text in {"1", "1.0", "icmp"}:
        return "icmp"

    return None


def _parse_int(value: Any) -> int | None:
    if _is_empty(value):
        return None

    try:
        return int(float(str(value).strip()))
    except ValueError:
        return None


def _parse_timestamp(value: Any) -> float | None:
    if _is_empty(value):
        return None

    if hasattr(value, "timestamp") and not isinstance(value, str):
        return float(value.timestamp())

    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        pass

    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        return None


def _parse_label(value: Any) -> str | None:
    if _is_empty(value):
        return None
    return str(value)


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True

    text = str(value).strip()
    return text == "" or text.lower() == "nan"
