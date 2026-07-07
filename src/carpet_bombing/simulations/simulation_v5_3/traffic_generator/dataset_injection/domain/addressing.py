"""Fonctions pures de manipulation d'adresses IP.

But:
- construire les IP victimes Mininet.
- parser les pools d'IP sources spoofees.
- normaliser les IP lues depuis les datasets.

Idee:
- aucune lecture de fichier, aucune dependance reseau.
- toutes les erreurs de format IP restent localisees ici.

Contient:
- build_victim_targets().
- parse_ip_pool().
- normalize_ip().
"""

from __future__ import annotations

from ipaddress import ip_address, ip_network


def build_victim_targets(
    *,
    victim_prefix: str,
    victim_gateway: str,
    victim_count: int,
    victim_ips: tuple[str, ...],
) -> tuple[str, ...]:
    if victim_ips:
        return tuple(str(ip_address(ip)) for ip in victim_ips)

    network = ip_network(victim_prefix, strict=False)
    gateway = ip_address(victim_gateway)

    targets = [
        str(host)
        for host in network.hosts()
        if host != gateway
    ]

    if not targets:
        raise ValueError(f"No usable victim IP in {victim_prefix}")

    return tuple(targets[:victim_count])


def parse_ip_pool(value: str) -> tuple[str, ...]:
    ips: list[str] = []

    for raw_part in value.split(","):
        part = raw_part.strip()
        if not part:
            continue

        if "/" in part:
            ips.extend(str(ip) for ip in ip_network(part, strict=False).hosts())
            continue

        if "-" in part:
            start_text, end_text = part.split("-", maxsplit=1)
            start = int(ip_address(start_text.strip()))
            end = int(ip_address(end_text.strip()))

            if start > end:
                raise ValueError(f"Invalid IP range: {part}")

            ips.extend(str(ip_address(ip_int)) for ip_int in range(start, end + 1))
            continue

        ips.append(str(ip_address(part)))

    if not ips:
        raise ValueError("Source IP pool is empty.")

    return tuple(ips)


def normalize_ip(value: object) -> str | None:
    if value is None:
        return None

    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None

    try:
        return str(ip_address(text))
    except ValueError:
        return None