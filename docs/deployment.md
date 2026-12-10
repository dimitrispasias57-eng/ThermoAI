# Deployment and reproduction

## Native CPU deployment

From a clean checkout, install uv, then run `uv sync --frozen --python 3.12`. The lock contains cross-platform wheels and exact runtime and test dependency versions. The reference build uses uv 0.13.13. A development installation includes tests, browser tooling and the audit client. For serving only, use `uv sync --frozen --no-dev --python 3.12`. [uv installation](https://docs.astral.sh/uv/getting-started/installation/)

Start with `uv run --frozen --no-dev uvicorn thermoai.api:app --host 127.0.0.1 --port 8000`. Keep that terminal open. Ctrl+C stops it. On Windows, an existing checkout environment can start directly with `.\.venv\Scripts\python.exe -m uvicorn thermoai.api:app --host 127.0.0.1 --port 8000`. The browser entry is [localhost](http://127.0.0.1:8000). If another service occupies 8000, choose a different port and use it in the URL and example client.

For Windows directories synchronised by OneDrive, use `uv sync --frozen --link-mode copy --python 3.12` if package installation reports incompatible hardlinks (OS error 396). This uses copies from the package cache.

The dashboard, models and OpenAPI JSON are served from the local process. The optional Swagger UI at /docs loads its JavaScript and stylesheet from a CDN. Native runs emit structured request records to the server logger. The service is stateless across HTTP calls. Scenario parameters configure each run. Plant constants, training splits and controller settings live in the versioned Python modules. Updating them requires regenerating the benchmark and checking the report.

## Container deployment

```sh
docker compose up --build --wait
docker compose logs twin
docker compose down
```

The service binds its published port to loopback. The image installs the locked package as a wheel, runs as UID 10001, uses a read-only root filesystem in Compose and drops Linux capabilities. The image carries locally served assets and model weights. Network access is required for the initial build. Rebuild when source or model artifacts change. The health probe loads the model and checks that the worker can serve HTTP. Image base digests are pinned in the Dockerfile.

The supplied configuration targets a single-user local laboratory. A shared deployment would need authentication, admission control, concurrency limits and an operational owner. Request schemas bound simulation length and forecast horizon. Model parameters load from numeric JSON bundled in the release. The service exposes no model-upload or arbitrary-file endpoints.

## Verification and reproduction

```sh
uv sync --frozen --python 3.12
uv run ruff check .
uv run ruff format --check .
uv run pytest --cov=thermoai --cov-report=term-missing --cov-fail-under=85
uv run playwright install chromium
uv run python experiments/browser_check.py --capture
uv build --wheel
```

On Windows the browser check uses an installed Microsoft Edge when available. On a minimal Linux runner install Chromium system libraries with `uv run playwright install --with-deps chromium`. The check starts its own temporary server and stops it afterward.

For a fresh benchmark, run `uv run python experiments/run.py --output experiments/output/regenerated`, then `uv run python experiments/verify_release.py experiments/output/regenerated`. Train, calibrate, evaluate and serialise all artifacts in that order. The default output without --output is the package's artifacts directory. Use a separate output directory for comparisons. The comparator tolerates small floating-point variation and excludes timings and platform labels. Different BLAS or optimisation builds can change neural-network coefficients. Investigate platform differences by comparing forecast metrics as well as weights.

For dependency scanning, export the runtime closure with `uv export --frozen --no-dev --no-emit-project -o experiments/output/runtime.txt`, then run `uv run pip-audit --disable-pip --no-deps -r experiments/output/runtime.txt`. Create the output directory first if you have not run an experiment export. GitHub Actions automates lint, tests, audit, browser and container smoke on a Linux runner. The workflow never publishes an image or deploys a service.

## Operating checks

| Symptom | Check |
|---|---|
| /health returns 503 | Restore packaged models.json or regenerate the release and restart the process |
| A request returns 422 | Inspect the validation detail and schema, especially Celsius ranges, horizon length and step count |
| An interval looks narrow during a fault | Calibration covers healthy runs. Compare innovations, domain status and observed trajectory |
| Table and trend show different durations | The controller table covers the complete episode. The trend and KPI cards stop at the replay cursor |
| Regenerated timings differ | Compare scientific metrics with verify_release.py. Report timings with machine and execution boundary |
