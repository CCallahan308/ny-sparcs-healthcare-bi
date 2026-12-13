"""Capture full-page app screenshots for the README.

Development-only tool; not part of the pipeline or deployment. Requires:

    pip install playwright

and uses the locally installed Chrome browser (channel="chrome"), so no
Playwright browser download is needed. Marts must already be built.

    python scripts/capture_screenshots.py
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

OUT_DIR = ROOT / "docs" / "screenshots"
# CAPTURE_PORT avoids clashing with a developer's running instance.
PORT = int(os.environ.get("CAPTURE_PORT", "8502"))
BASE_URL = f"http://localhost:{PORT}"

PAGE_LABELS = [
    ("home", "Home"),
    ("executive_summary", "Executive Summary"),
    ("service_lines", "Service Lines"),
    ("payer_exposure", "Payer Exposure"),
    ("facility_benchmarks", "Facility Benchmarks"),
    ("process_control", "Process Control"),
    ("data_quality", "Data Quality"),
]


def wait_for_server(timeout_seconds: float = 60.0) -> None:
    import urllib.request

    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/_stcore/health", timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(1.0)
    raise RuntimeError("Streamlit did not become healthy in time")


CONTENT_SELECTOR = (
    ".js-plotly-plot, [data-testid='stMetricValue'], "
    "[data-testid='stDataFrame'], [data-testid='stJson'], "
    "[data-testid='stAlert']"
)


def settle(page) -> None:
    """Wait until the page has fully streamed in and charts have painted.

    Streamlit delivers elements progressively; leaving early captures blank
    charts and missing tables. We poll a content selector count until it
    stops changing, with a hard cap so text-only pages cannot hang.
    """
    page.wait_for_load_state("networkidle")
    # Some text-only pages carry no element matching CONTENT_SELECTOR.
    with contextlib.suppress(Exception):
        page.wait_for_selector(CONTENT_SELECTOR, timeout=15_000)
    page.wait_for_function(
        """() => new Promise(resolve => {
            const selector = ".js-plotly-plot svg .scatter, "
                + "[data-testid='stDataFrame'], [data-testid='stMetric'], "
                + "[data-testid='stAlert'], h4, h5, [data-testid='stExpander'], "
                + "[data-testid='stJson']";
            let last = -1, stable = 0;
            const timer = setInterval(() => {
                const count = document.querySelectorAll(selector).length;
                if (count === last) {
                    stable += 1;
                    if (stable >= 3) { clearInterval(timer); resolve(true); }
                } else { stable = 0; last = count; }
            }, 500);
            setTimeout(() => { clearInterval(timer); resolve(true); }, 20000);
        })""",
        timeout=30_000,
    )
    page.wait_for_timeout(1500)


HERO_FRAME = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@500&display=swap');
body { margin: 0; }
#frame { padding: 56px 64px 64px; width: max-content;
         background: linear-gradient(135deg, #0B4F47 0%%, #12897A 100%%); }
.window { border-radius: 14px; overflow: hidden; background: #fff;
          box-shadow: 0 30px 60px rgba(4, 30, 26, .35), 0 0 0 1px rgba(255, 255, 255, .15); }
.bar { height: 46px; background: #EEF2F1; display: flex; align-items: center; gap: 9px;
       padding: 0 18px; border-bottom: 1px solid #DCE3E1; }
.bar i { width: 13px; height: 13px; border-radius: 50%%; display: block; }
.url { margin-left: 22px; flex: 1; max-width: 560px; height: 28px; border-radius: 8px;
       background: #fff; border: 1px solid #DCE3E1; font: 500 13px Inter, sans-serif;
       color: #5B6663; display: flex; align-items: center; padding: 0 12px; }
img { display: block; width: %(width)spx; }
</style></head><body><div id="frame"><div class="window">
<div class="bar"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i>
<i style="background:#28C840"></i><div class="url">localhost:8501/Executive_Summary</div></div>
<img src="data:image/png;base64,%(png)s"></div></div></body></html>"""


def capture_hero(browser) -> None:
    """Capture the Executive Summary at a laptop viewport, sidebar included,
    framed in a browser window for the top of the README."""
    import base64

    width, height = 1440, 900
    page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
    page.goto(f"{BASE_URL}/Executive_Summary", wait_until="networkidle")
    page.add_style_tag(
        content="[data-testid='stToolbar'], [data-testid='stStatusWidget'], "
        "[data-testid='stHeader'] {display: none;}"
    )
    settle(page)
    raw = page.screenshot()
    page.set_content(
        HERO_FRAME % {"width": width, "png": base64.b64encode(raw).decode()},
        wait_until="networkidle",
    )
    destination = OUT_DIR / "hero.png"
    page.locator("#frame").screenshot(path=str(destination))
    page.close()
    print(f"captured {destination.name}")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app/Home.py",
            f"--server.port={PORT}",
            "--server.headless=true",
            "--browser.gatherUsageStats=false",
        ],
        cwd=ROOT,
    )
    try:
        wait_for_server()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 1000}, device_scale_factor=2)
            page.goto(BASE_URL, wait_until="networkidle")
            # Streamlit lays out its scroll container to the viewport; a tall
            # viewport puts every section in view so nothing is cut off.
            page.set_viewport_size({"width": 1400, "height": 3800})
            settle(page)
            for file_stem, label in PAGE_LABELS:
                # Direct URL loads give every page a fresh render; client-side
                # sidebar navigation left below-fold charts unpainted.
                # Home is the app root; /Home is not a page and shows a
                # "Page not found" dialog.
                path = "" if label == "Home" else label.replace(" ", "_")
                page.goto(f"{BASE_URL}/{path}", wait_until="networkidle")
                page.set_viewport_size({"width": 1400, "height": 3800})
                # Hide deploy/menu chrome so captures show only app content.
                page.add_style_tag(
                    content="[data-testid='stToolbar'], "
                    "[data-testid='stStatusWidget'] {display: none;}"
                )
                settle(page)
                destination = OUT_DIR / f"{file_stem}.png"
                # Streamlit reports body scrollHeight 0 (the app scrolls in
                # an inner container), which blanks full_page captures.
                # Screenshot the main container element instead.
                page.locator('[data-testid="stMainBlockContainer"]').screenshot(
                    path=str(destination)
                )
                print(f"captured {destination.name}")
            capture_hero(browser)
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=15)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
