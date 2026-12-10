"""Episode-level engineering metrics with explicit energy and time boundaries."""

import numpy as np

from .data import Episode
from .physics import DT, PLANT, ROOM_MAX, ROOM_MIN, SERVER_MAX


def operating(e: Episode) -> dict:
    room, server = e.truth[1:].T
    it = float(sum(e.inputs.it) * DT / 3600)
    electricity = float(sum(e.power) * DT / 3600)
    return {
        "it_kwh": it,
        "cooling_kwh": electricity,
        "delivered_kwh_th": float(sum(e.demand) * DT / 3600),
        "peak_kw_th": float(max(e.demand)),
        "pue_proxy": (it + electricity) / it,
        "room_peak_c": float(max(room)),
        "server_peak_c": float(max(server)),
        "violation_minutes": int(
            np.count_nonzero((room > ROOM_MAX) | (room < ROOM_MIN) | (server > SERVER_MAX))
            * DT
            / 60
        ),
        "degree_minutes": float(
            sum(
                np.maximum(room - ROOM_MAX, 0)
                + np.maximum(ROOM_MIN - room, 0)
                + np.maximum(server - SERVER_MAX, 0)
            )
            * DT
            / 60
        ),
        "terminal_storage_change_kwh": float(
            (e.truth[-1] - e.truth[0]) @ np.array([PLANT.room_c, PLANT.server_c]) / 3600
        ),
        "fallback_steps": int(sum(e.fallback)),
    }
