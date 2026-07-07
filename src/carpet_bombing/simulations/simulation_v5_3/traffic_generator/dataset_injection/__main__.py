"""Point d'entree executable du module dataset_injection.

But:
- permettre le lancement direct du dossier dataset_injection avec python3.
- garder l'execution separee de la logique metier.

Idee:
- si le module est lance comme package, utiliser les imports relatifs.
- si le dossier est lance directement, ajouter traffic_generator au sys.path.

Contient:
- uniquement le pont vers la CLI.
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__:
    from .presentation.cli import main
else:
    package_parent = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(package_parent))
    from dataset_injection.presentation.cli import main


if __name__ == "__main__":
    main()