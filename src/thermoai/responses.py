"""Public response contracts for the engineering endpoints."""

from pydantic import BaseModel

Pair = tuple[float, float]


class OperatingMetrics(BaseModel):
    it_kwh: float
    cooling_kwh: float
    delivered_kwh_th: float
    peak_kw_th: float
    pue_proxy: float
    room_peak_c: float
    server_peak_c: float
    violation_minutes: int
    degree_minutes: float
    terminal_storage_change_kwh: float
    fallback_steps: int


class Alert(BaseModel):
    minute: int
    reason: str


class DiagnosticResult(BaseModel):
    statistical: list[bool]
    learned: list[bool]
    alerts: list[Alert]


class Point(BaseModel):
    minute: int
    room_c: float
    server_c: float
    ambient_c: float
    it_kw: float
    command_kw: float
    cooling_kw: float
    electric_kw: float
    missing: tuple[bool, bool]
    fallback: bool
    alert: bool
    event_active: bool


class HorizonPoint(BaseModel):
    ahead_min: int
    room_hold_demand_kw_th: float
    mean_c: Pair
    lower_c: Pair
    upper_c: Pair


class ForecastResult(BaseModel):
    model: str
    outside_training_range: bool
    nominal_coverage: float
    path: list[HorizonPoint]
