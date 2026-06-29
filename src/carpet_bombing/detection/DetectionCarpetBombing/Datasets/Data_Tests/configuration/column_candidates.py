"""Semantic aliases used exclusively by schema detection."""

from typing import Final


SEMANTIC_COLUMN_CANDIDATES: Final[dict[str, tuple[str, ...]]] = {
    "timestamp": ("timestamp", "flow start time", "start time", "datetime"),
    "flow_id": ("flow id", "flowid", "connection id"),
    "source_ip": ("source ip", "src ip", "srcip", "source address"),
    "destination_ip": (
        "destination ip",
        "dest ip",
        "dst ip",
        "dstip",
        "destination address",
    ),
    "source_port": ("source port", "src port", "sport"),
    "destination_port": ("destination port", "dest port", "dst port", "dport"),
    "protocol": ("protocol", "proto"),
    "flow_duration": ("flow duration", "duration"),
    "total_fwd_packets": ("total fwd packets", "total forward packets"),
    "total_bwd_packets": ("total backward packets", "total bwd packets"),
    "total_fwd_bytes": (
        "total length of fwd packets",
        "total fwd bytes",
        "subflow fwd bytes",
    ),
    "total_bwd_bytes": (
        "total length of bwd packets",
        "total bwd bytes",
        "subflow bwd bytes",
    ),
    "flow_bytes_per_second": ("flow bytes/s", "flow bytes per second"),
    "flow_packets_per_second": ("flow packets/s", "flow packets per second"),
    "label": ("label", "class", "category", "attack"),
}
