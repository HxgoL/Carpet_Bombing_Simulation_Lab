"""Gestion du rythme de replay.

But:
- isoler les sleeps du reste du code.
- supporter soit un PPS fixe, soit les timestamps du dataset.

Idee:
- preserve_timing=false utilise 1 / pps.
- preserve_timing=true rejoue les delais entre timestamps avec un speedup.

Contient:
- ReplayPacer.
"""

from __future__ import annotations

import time


class ReplayPacer:
    def __init__(
        self,
        *,
        pps: int,
        preserve_timing: bool,
        speedup: float,
    ) -> None:
        self._pps = max(pps, 1)
        self._preserve_timing = preserve_timing
        self._speedup = max(speedup, 0.001)
        self._previous_timestamp: float | None = None

    def wait(self, timestamp: float | None = None) -> None:
        if not self._preserve_timing:
            time.sleep(1.0 / self._pps)
            return

        if timestamp is None:
            return

        if self._previous_timestamp is None:
            self._previous_timestamp = timestamp
            return

        delay = max(0.0, timestamp - self._previous_timestamp)
        self._previous_timestamp = timestamp
        time.sleep(delay / self._speedup)