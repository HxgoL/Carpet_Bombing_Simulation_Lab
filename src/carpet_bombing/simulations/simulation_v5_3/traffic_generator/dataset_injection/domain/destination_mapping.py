"""Mapping pur original_ip -> mininet_ip.

But:
- repartir les destinations originales du dataset sur les victimes Mininet.
- garder cette regle testable sans JSON ni Scapy.

Idee:
- le stockage JSON est gere ailleurs.
- ce fichier ne fait que calculer et maintenir le mapping en memoire.

Contient:
- DestinationMapping.
"""

from __future__ import annotations


class DestinationMapping:
    def __init__(
        self,
        *,
        victim_targets: tuple[str, ...],
        existing_mapping: dict[str, str] | None = None,
    ) -> None:
        if not victim_targets:
            raise ValueError("victim_targets cannot be empty.")

        self._victim_targets = victim_targets
        self._mapping = dict(existing_mapping or {})

    def resolve(self, original_ip: str) -> str:
        if original_ip not in self._mapping:
            index = len(self._mapping) % len(self._victim_targets)
            self._mapping[original_ip] = self._victim_targets[index]

        return self._mapping[original_ip]

    def as_dict(self) -> dict[str, str]:
        return dict(self._mapping)