import numpy as np
import pytest
from fastapi.testclient import TestClient

from thermoai.api import app

client = TestClient(app)


def test_integrated_run_and_served_release():
    assert client.get("/health").json()["status"] == "ready"
    assert "Cooling overview" in client.get("/").text
    assert client.get("/assets/app.js").status_code == 200
    s = {"steps": 30, "scenario": "degradation", "seed": 60}
    e = client.post("/api/simulation", json=s).json()
    assert len(e["points"]) == 30
    comparisons = client.post("/api/optimisation", json=s).json()
    assert e["summary"] == comparisons["hybrid"]
    assert client.post("/api/anomalies", json=s).json()["alerts"] == e["alerts"]
    report = client.get("/api/evaluation").json()
    assert report["sample"]["test"] == len(report["control"]["normal"]["hybrid"]["episodes"])
    for path in ("/api/forecast", "/api/optimisation", "/api/anomalies", "/api/simulation"):
        assert path in client.get("/openapi.json").json()["paths"]


def test_conditional_forecast_interval_and_domain_warning():
    plan = [{"it_kw": 201, "ambient_c": 40, "command_kw": 100}] * 6
    value = client.post("/api/forecast", json={"room_c": 25, "server_c": 40, "plan": plan}).json()
    assert value["outside_training_range"]
    for point in value["path"]:
        assert np.all(np.array(point["lower_c"]) < point["mean_c"])
        assert np.all(np.array(point["upper_c"]) > point["mean_c"])
    assert value["path"][-1]["ahead_min"] == 30


@pytest.mark.parametrize(
    "route,payload",
    [
        ("simulation", {"steps": 50000}),
        ("optimisation", {"load": 2}),
        ("anomalies", {"scenario": "unknown"}),
        ("forecast", {"room_c": 20, "server_c": 33, "plan": []}),
        ("simulation", {"arbitrary_key": 42}),
    ],
)
def test_invalid_requests(route, payload):
    assert client.post("/api/" + route, json=payload).status_code == 422
