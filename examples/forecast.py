"""Request a half-hour conditional forecast from a running local twin."""

import json
import sys
from urllib.request import Request, urlopen

base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
plan = [{"it_kw": 105, "ambient_c": 24, "command_kw": 100}] * 6
body = {"room_c": 24, "server_c": 36, "model": "hybrid", "plan": plan}
request = Request(
    base + "/api/forecast",
    data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=5) as response:
    forecast = json.load(response)
for point in forecast["path"]:
    print(
        f"+{point['ahead_min']:2d} min  room {point['mean_c'][0]:5.2f} °C  "
        f"90% band [{point['lower_c'][0]:.2f}, {point['upper_c'][0]:.2f}]  "
        f"hold demand {point['room_hold_demand_kw_th']:.1f} kW thermal"
    )
