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
            if capture:
                page.locator('a[href="#experiments"]').click()
                page.locator("#experiments").evaluate(
                    "(el) => window.scrollTo(0, window.scrollY + el.getBoundingClientRect().top - 16)"
                )
                page.screenshot(path=out / "fault-analysis.png")
            page.set_viewport_size({"width": 390, "height": 844})
            page.evaluate("window.scrollTo(0,0)")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors, errors
            browser.close()
            print(
                "Browser passed desktop replay, fault injection, forecasts, tables and mobile layout."
            )
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    verify(parser.parse_args().capture)
