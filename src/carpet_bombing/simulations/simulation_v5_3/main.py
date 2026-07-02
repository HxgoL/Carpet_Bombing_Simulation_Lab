"""Point d'entree general de la simulation V5.3.

Lancer depuis la racine du depot, dans WSL :

    poetry install --with netlab
    VENV_PYTHON="$(poetry env info --executable)"
    unset PYTHONPATH

    sudo env PATH="$PATH" "$VENV_PYTHON" \
      src/carpet_bombing/simulations/simulation_v5_3/main.py \
      --backend containernet

Options principales :

    --backend mininet|containernet
    --auto-scenario normal|single_target|carpet
    --duration SECONDES
    --attack-duration SECONDES
    --warmup SECONDES
    --pps PAQUETS_PAR_SECONDE
    --protocol icmp|udp|tcp_syn|dns_amp|mixed
    --fragment-mode manual|auto|none

Ce fichier reste volontairement mince : la vraie composition de la simulation
est dans ``presentation.main``.
"""

from __future__ import annotations

import sys
from pathlib import Path


# Un lancement direct de ce fichier n'ajoute pas automatiquement ``src`` au
# chemin d'import Python. On l'ajoute pour permettre :
#   python src/carpet_bombing/simulations/simulation_v5_3/main.py
SOURCE_DIRECTORY = Path(__file__).resolve().parents[3]

if str(SOURCE_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIRECTORY))


from carpet_bombing.simulations.simulation_v5_3.presentation.main import (
    main,
)


if __name__ == "__main__":
    main()
