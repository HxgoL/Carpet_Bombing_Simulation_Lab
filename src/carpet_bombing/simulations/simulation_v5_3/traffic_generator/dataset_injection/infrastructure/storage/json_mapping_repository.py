"""Persistance JSON du mapping original_ip -> mininet_ip.

But:
- isoler la lecture/ecriture JSON.
- garder le domain DestinationMapping sans dependance filesystem.

Idee:
- le fichier contient des metadonnees et un champ mapping.
- on reste compatible avec un ancien JSON qui serait directement un dictionnaire.

Contient:
- JsonMappingRepository.
"""

from __future__ import annotations

import json
from pathlib import Path


class JsonMappingRepository:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> dict[str, str]:
        if not self._path.exists():
            return {}

        payload = json.loads(self._path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return {}

        mapping = payload.get("mapping", payload)

        if not isinstance(mapping, dict):
            return {}

        return {
            str(original_ip): str(mininet_ip)
            for original_ip, mininet_ip in mapping.items()
        }

    def save(self, *, mapping: dict[str, str], victim_prefix: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "version": 1,
            "victim_prefix": victim_prefix,
            "mapping": mapping,
        }

        self._path.write_text(
            json.dumps(payload, indent=2, sort_keys=True),
            encoding="utf-8",
        )
