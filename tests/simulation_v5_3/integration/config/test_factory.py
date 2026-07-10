"""Tests d'intégration de la factory de configuration V5.3."""

import pytest

from carpet_bombing.simulations.simulation_v5_3.config.factory import (
    build_simulation_config,
)


@pytest.mark.integration
def test_builds_complete_default_configuration() -> None:
    """Vérifie que la factory représente toute la topologie simple actuelle."""

    config = build_simulation_config()

    assert [attacker.name for attacker in config.attackers] == ["replay_host"]
    assert [router.name for router in config.routers] == ["gw"]
    assert [switch.name for switch in config.switches] == ["s_attack", "s3"]
    assert any(
        link.left_node == "replay_host"
        and link.left_interface == "rh-eth0"
        and link.left_ip_cidr == "10.0.1.1/24"
        for link in config.links
    )

    assert len(config.victims) == 50
    assert config.victims[0].ip_cidr == "10.0.0.1/24"
    assert config.victims[-1].ip_cidr == "10.0.0.50/24"

    assert len(config.links) == 53
    assert len(config.routes) == 51
    assert len(config.monitoring.host_monitors) == 15
    assert config.monitoring.prefix_monitor.node_name == "gw"
    assert config.monitoring.prefix_monitor.interface == "gw-eth1"
    assert all(path.exists() for path in vars(config.scripts).values())


@pytest.mark.integration
def test_applies_runtime_overrides() -> None:
    """Vérifie que les arguments d'exécution remplacent les défauts."""

    config = build_simulation_config(
        scenario_name="carpet",
        duration_seconds=60,
        attack_duration_seconds=40,
        warmup_seconds=10,
        packets_per_second=250,
        protocol="udp",
        fragment_mode="none",
    )

    assert config.scenario.name == "carpet"
    assert config.scenario.duration_seconds == 60
    assert config.scenario.warmup_seconds == 10
    assert config.attack.duration_seconds == 40
    assert config.attack.packets_per_second == 250
    assert config.attack.protocol == "udp"
    assert config.attack.fragment_mode == "none"
