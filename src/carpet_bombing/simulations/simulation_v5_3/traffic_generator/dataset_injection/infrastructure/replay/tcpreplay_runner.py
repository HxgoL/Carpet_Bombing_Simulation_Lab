"""Adaptateur minimal autour de tcpreplay.

But:
- rejouer un PCAP brut avec tcpreplay quand aucune reecriture IP n'est demandee.
- separer l'appel subprocess du replayer PCAP.

Idee:
- tcpreplay est rapide mais ne fait pas le mapping destination ici.
- si rewrite_destinations=true, le module utilise Scapy a la place.

Contient:
- can_use_tcpreplay().
- run_tcpreplay().
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def can_use_tcpreplay() -> bool:
    return shutil.which("tcpreplay") is not None


def run_tcpreplay(*, pcap_path: Path, interface: str, pps: int) -> None:
    command = [
        "tcpreplay",
        "--intf1",
        interface,
        "--pps",
        str(max(pps, 1)),
        str(pcap_path),
    ]
    subprocess.run(command, check=True)