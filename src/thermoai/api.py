"""Local research API and dashboard entry point."""

import json
import logging
from pathlib import Path
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from markdown_it import MarkdownIt

from .lab import SimulationResult, anomalies, forecast, model, optimise, simulation
from .models import ASSETS
from .responses import DiagnosticResult, ForecastResult, OperatingMetrics

app = FastAPI(
    title="ThermoAI · Thermal laboratory",
    version="1.0.2",
    description="Synthetic cooling experiments. Powers in kW, temperatures in °C, times in minutes.",
)
logger = logging.getLogger("uvicorn.error")
WEB = Path(__file__).parent / "assets"


@app.middleware("http")
async def access_log(request: Request, call_next):
    start = perf_counter()
    response = await call_next(request)
    logger.info(
        json.dumps(
            {
                "event": "request",
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "ms": round((perf_counter() - start) * 1000, 2),
            }
        )
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(FileNotFoundError)
async def missing_artifact(request: Request, exc: FileNotFoundError):
    logger.error(json.dumps({"event": "artifact_missing", "path": request.url.path}))
    return JSONResponse(
        status_code=503,
        content={"detail": "Required asset missing. Restore the release or run the benchmark."},
    )


@app.get("/health")
def health():
    return {"status": "ready", "artifact_version": model().bundle["version"]}


app.post("/api/simulation", response_model=SimulationResult)(simulation)
app.post("/api/forecast", response_model=ForecastResult)(forecast)
app.post("/api/optimisation", response_model=dict[str, OperatingMetrics])(optimise)
app.post("/api/anomalies", response_model=DiagnosticResult)(anomalies)


@app.get("/api/evaluation")
def evaluation():
    return FileResponse(ASSETS / "benchmark.json", media_type="application/json")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(WEB / "index.html")


@app.get("/guide", response_class=HTMLResponse, include_in_schema=False)
def user_guide():
    source = (WEB / "user-guide.md").read_text(encoding="utf-8")
    content = MarkdownIt("commonmark", {"html": False}).enable("table").render(source)
    return (WEB / "guide.html").read_text(encoding="utf-8").replace("<!-- guide -->", content)


app.mount("/assets", StaticFiles(directory=WEB), name="assets")
