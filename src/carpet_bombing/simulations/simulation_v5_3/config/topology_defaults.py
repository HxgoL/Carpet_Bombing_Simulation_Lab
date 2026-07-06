"""Topologie V5.3 simple : replay_host -> gw -> victim_switch -> victims."""

from __future__ import annotations

import random
from ipaddress import ip_address

from .defaults import (
    ROUTER_LINK_DELAY,
    VICTIM_GATEWAY,
    VICTIM_LINK_BANDWIDTH_MBPS,
    VICTIM_LINK_DELAY,
    VICTIM_LINK_LOSS_PERCENT,
    VICTIM_SWITCH_NAME,
)

VICTIM_COUNT = 50
MONITORED_VICTIM_COUNT = 15
MONITORED_VICTIM_RANDOM_SEED = 53

ATTACKER_DEFINITIONS = (
    {
        "name": "replay_host",
        "ip_cidr": "10.0.1.1/24",
        "gateway": "10.0.1.254",
        "switch_name": "s_attack",
        "simulated_source_range": "192.0.2.10-192.0.2.250",
        "carpet_target_range": f"10.0.0.1-10.0.0.{VICTIM_COUNT}",
    },
)

ACTIVE_VICTIM_IPS = tuple(
    f"10.0.0.{index}"
    for index in range(1, VICTIM_COUNT + 1)
)

ROUTER_NAMES = ("gw",)

SWITCH_NAMES = (
    "s_attack",
    VICTIM_SWITCH_NAME,
)

CORE_LINK_DEFINITIONS = (
    {
        "left_node": "gw",
        "right_node": "s_attack",
        "left_interface": "gw-eth0",
        "left_ip_cidr": "10.0.1.254/24",
        "delay": ROUTER_LINK_DELAY,
    },
    {
        "left_node": "gw",
        "right_node": VICTIM_SWITCH_NAME,
        "left_interface": "gw-eth1",
        "left_ip_cidr": f"{VICTIM_GATEWAY}/24",
        "bandwidth_mbps": VICTIM_LINK_BANDWIDTH_MBPS,
        "delay": VICTIM_LINK_DELAY,
        "loss_percent": VICTIM_LINK_LOSS_PERCENT,
    },
)

ROUTE_DEFINITIONS = ()

_rng = random.Random(MONITORED_VICTIM_RANDOM_SEED)
MONITORED_ACTIVE_VICTIM_IPS = tuple(
    sorted(
        _rng.sample(
            list(ACTIVE_VICTIM_IPS),
            k=min(MONITORED_VICTIM_COUNT, len(ACTIVE_VICTIM_IPS)),
        ),
        key=ip_address,
    )
)

UNMONITORED_ACTIVE_VICTIM_IPS = tuple(
    ip
    for ip in ACTIVE_VICTIM_IPS
    if ip not in MONITORED_ACTIVE_VICTIM_IPS
)

TARGET_PREFIX = "10.0.0.0/24"
PREFIX_MONITOR_NODE = "gw"
PREFIX_MONITOR_INTERFACE = "gw-eth1"
MONITORING_SAMPLE_INTERVAL_SECONDS = 1.0