"""Exercise real browser controls. Optional --capture writes documentation PNGs."""

import argparse
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


def verify(capture: bool):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "thermoai.api:app", "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(150):
            try:
                with urlopen(url + "/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as pw:
            edge = (
                Path(os.environ.get("ProgramFiles(x86)", ""))
                / "Microsoft/Edge/Application/msedge.exe"
            )
            browser = pw.chromium.launch(executable_path=str(edge) if edge.exists() else None)
            page = browser.new_page(viewport={"width": 1512, "height": 1000}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(url)
            expect(page.locator("#thermal polyline")).to_have_count(2)
            expect(page.locator("#controls tr")).to_have_count(3)
            expect(page.locator("#models tr")).to_have_count(6)
            expect(page.get_by_text("Heat removed now", exact=True)).to_be_visible()
            expect(page.get_by_text("Cooling power now", exact=True)).to_be_visible()
            expect(page.locator("#thermal .limit-label")).to_have_text("27 °C room limit")
            expect(page.locator("#intervalLegend")).to_contain_text("with healthy equipment")
            expect(page.locator("#forecastWarning")).to_be_hidden()
            headers = page.locator("#experiments table").first.get_by_role("columnheader")
            expect(headers.nth(1)).to_have_text("Time outside limits")
            expect(page.get_by_text("Full 12-hour totals at every replay time")).to_be_visible()
            if capture:
                out = Path("docs/images")
                out.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=out / "overview.png")
            before = page.locator("#clock").inner_text()
            page.locator("#play").click()
            expect(page.locator("#clock")).not_to_have_text(before)
            page.locator("#play").click()
            page.locator("#scenario").select_option("failure")
            page.locator("#run").click()
            expect(page.locator("#run")).to_be_enabled()
            expect(page.locator("#alerts")).to_contain_text("·")
            page.locator("#model").select_option("physics")
            page.locator("#cursor").fill("85")
            expect(page.locator("#clock")).to_have_text("07:10")
            expect(page.locator("#forecastWarning")).to_contain_text("Cooling failure active")
            expect(page.locator("#controls tr").first.locator("td").nth(1)).to_have_text("340 min")
            if capture:
                page.locator('a[href="#experiments"]').click()
                page.locator("#experiments").evaluate(
                    "(el) => window.scrollTo(0, window.scrollY + el.getBoundingClientRect().top - 16)"
                )
                page.screenshot(path=out / "fault-analysis.png")
            # The last six sensor samples have progressively shorter scheduled forecasts.
            page.locator("#cursor").fill("142")
            expect(page.locator("#forecastNote")).to_contain_text("+5 min")
            expect(page.locator("#clock")).to_have_text("11:55")
            page.locator("#play").click()
            expect(page.locator("#clock")).to_have_text("12:00")
            expect(page.locator("#forecastNote")).to_contain_text("End of episode")
            expect(page.locator("#intervalLegend")).to_be_hidden()
            expect(page.locator("#thermal polyline")).to_have_count(1)
            hybrid_row = page.locator("#controls tr").filter(has_text="Hybrid predictive")
            meter = page.locator("#kpis .metric").filter(has_text="Cooling energy so far")
            expect(meter.locator("strong")).to_have_text(
                hybrid_row.locator("td").nth(2).inner_text()
            )
            expect(page.locator("#play")).to_contain_text("Replay")
            page.locator("#play").click()
            expect(page.locator("#clock")).to_have_text("00:05")
            page.locator("#play").click()
            expect(page.locator("#intervalLegend")).to_be_visible()
            expect(page.locator("#thermal polyline")).to_have_count(2)
            expect(page.locator("#forecastWarning")).to_be_hidden()
            page.set_viewport_size({"width": 390, "height": 844})
            page.evaluate("window.scrollTo(0,0)")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.get_by_role("link", name="User guide").click()
            expect(page.get_by_role("heading", name="A first run with ThermoAI")).to_be_visible()
            expect(page.get_by_role("cell", name="Heat removed now · kWₜₕ")).to_be_visible()
            expect(
                page.get_by_role("heading", name="How the calculations are checked")
            ).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.get_by_role("link", name="Return to dashboard").click()
            expect(page.locator("#controls tr")).to_have_count(3)
            assert not errors, errors
            browser.close()
            print(
                "Browser passed fault injection, full replay, endpoint energy, restart and mobile layout."
            )
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    verify(parser.parse_args().capture)
