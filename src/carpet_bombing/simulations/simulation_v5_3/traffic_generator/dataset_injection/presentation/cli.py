"""Interface ligne de commande du module dataset_injection.

But:
- parser les arguments utilisateur.
- lancer le cas d'utilisation applicatif.

Idee:
- la CLI ne connait ni Scapy, ni CSV, ni JSON.
- elle transforme seulement --config en InjectionConfig.

Contient:
- parse_args().
- main().
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dataset_injection.application.injection_service import InjectionService
from dataset_injection.infrastructure.config.yaml_config_loader import (
    load_injection_config,
)


def main() -> None:
    args = parse_args()
    config = load_injection_config(args.config)
    InjectionService(config).run()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Replay PCAP, CSV or Excel datasets inside V5.3 Mininet."
    )
    parser.add_argument("--config", required=True, type=Path)
    return parser.parse_args()