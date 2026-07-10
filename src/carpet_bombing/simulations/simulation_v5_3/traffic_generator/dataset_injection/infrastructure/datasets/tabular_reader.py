"""Lecture streaming des datasets CSV et Excel.

But:
- lire les fichiers tabulaires.
- exposer des PacketRecord normalises au reste du module.

Idee:
- CSV est lu en streaming pour supporter de gros fichiers.
- Excel passe par pandas car c'est la dependance standard deja presente.

Contient:
- iter_packet_records().
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterator

from ...domain.models import DatasetMode, PacketRecord
from .column_parser import row_to_record


def iter_packet_records(path: Path, mode: DatasetMode) -> Iterator[PacketRecord]:
    if mode == "csv":
        yield from _iter_csv(path)
        return

    if mode == "excel":
        yield from _iter_excel(path)
        return

    raise ValueError(f"Unsupported tabular mode: {mode}")


def _iter_csv(path: Path) -> Iterator[PacketRecord]:
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            yield row_to_record(dict(row))


def _iter_excel(path: Path) -> Iterator[PacketRecord]:
    import pandas as pd

    frame = pd.read_excel(path)
    for row in frame.to_dict(orient="records"):
        yield row_to_record(row)
