"""Containernet availability checks."""

from __future__ import annotations

from importlib import import_module
from typing import Any


class ContainernetUnavailableError(RuntimeError):
    """Raised when the Containernet fork is not importable."""


def load_containernet_class() -> Any:
    """Return the Containernet network class or raise an actionable error."""

    try:
        mininet_net = import_module("mininet.net")
    except ImportError as exc:
        raise ContainernetUnavailableError(
            "Backend containernet demande le paquet Mininet/Containernet, "
            "mais le module mininet.net est introuvable. "
            "Installe les dependances avec: poetry install --with netlab"
        ) from exc

    containernet_class = getattr(mininet_net, "Containernet", None)
    if containernet_class is None:
        mininet_path = getattr(mininet_net, "__file__", "chemin inconnu")
        raise ContainernetUnavailableError(
            "Backend containernet demande le fork Containernet, mais le "
            "module mininet importe ne fournit pas mininet.net.Containernet. "
            f"Module importe: {mininet_path}. "
            "Le paquet Ubuntu mininet seul ne suffit pas. Lance: "
            "poetry install --with netlab, puis verifie que "
            'VENV_PYTHON="$(poetry env info --executable)" pointe vers '
            "l'environnement Poetry avant de relancer avec sudo env."
        )

    return containernet_class
