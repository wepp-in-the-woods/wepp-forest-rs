"""Exercise the offline viewer, checking controls and numbers against the CSV."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

folder = Path(sys.argv[1]).resolve()
with (folder / "metrics.csv").open() as f:
    rows = {(r["event"], r["schedule"], r["router"]): r for r in csv.DictReader(f)}
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True, executable_path=sys.argv[2] if len(sys.argv) > 2 else None
    )
    page = browser.new_page(offline=True, viewport={"width": 1320, "height": 960})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request", lambda r: None if r.url.startswith("file:") else errors.append(r.url)
    )
    page.goto((folder / "storm.html").as_uri())
    for ev in ["jan97", "dec05", "jan17", "apr18", "oct21"]:
        page.select_option("#event", ev)
        for left, right in [("route600", "volume60"), ("route60", "volume600")]:
            page.select_option("#left", left)
            page.select_option("#right", right)
            for i, name in enumerate([left, right]):
                for j, mode in enumerate(["generated", "uniform", "station"]):
                    r = rows[ev, mode, name]
                    values = (
                        page.locator("#rows tr")
                        .nth(1 + 3 * i + j)
                        .locator("td")
                        .all_text_contents()
                    )
                    for k, field in [
                        (2, "peak30"),
                        (4, "mean_day"),
                        (7, "rmse48_halfhour"),
                        (8, "peak48h"),
                    ]:
                        assert abs(float(values[k]) - float(r[field])) <= 0.00501
            assert page.locator(".grid circle").count() == 192
            assert "NaN" not in page.locator("main").inner_html()
        page.check("#supply")
        assert (
            page.locator("#graphA").inner_html() == page.locator("#graphB").inner_html()
        )
        page.uncheck("#supply")
    page.locator("#graphA").focus()
    before = page.locator("#read").inner_text()
    page.keyboard.press("ArrowRight")
    assert before != page.locator("#read").inner_text()
    page.select_option("#event", "jan97")
    page.select_option("#left", "route600")
    page.select_option("#right", "volume60")
    page.locator("#graphA").blur()
    assert page.locator("#overview tr").count() == 6
    page.screenshot(path=folder / "desktop.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 820})
    page.wait_for_function("document.documentElement.scrollWidth<=390")
    page.screenshot(path=folder / "mobile.png", full_page=True)
    assert not errors, errors
    browser.close()
