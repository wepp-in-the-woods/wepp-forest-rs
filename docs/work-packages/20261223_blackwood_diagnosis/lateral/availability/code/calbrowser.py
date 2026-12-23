"""Check the standalone calibrated report with network access disabled."""

import csv
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path("results")
with (root / "calibrated-scores.csv").open() as f:
    scores = {(r["period"], r["model"]): r for r in csv.DictReader(f)}
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        executable_path=str(
            next(
                Path.home().glob(
                    ".cache/ms-playwright/chromium_headless_shell-1217/*/chrome-headless-shell"
                )
            )
        ),
    )
    t = browser.new_page(viewport={"width": 1320, "height": 1070}, offline=True)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.on(
        "request",
        lambda r: (
            None if r.url.startswith(("file:", "blob:")) else errors.append(r.url)
        ),
    )
    t.set_default_timeout(5000)
    t.goto((root / "calibrated.html").resolve().as_uri())
    assert not errors, errors
    t.screenshot(path="calibrated.png")
    for period in t.locator("#period option").evaluate_all(
        "(options)=>options.map(e=>e.value)"
    ):
        t.select_option("#period", period)
        for i, k in enumerate(["F25", "R25", "F10", "R10"]):
            row = t.locator("#scores tr").nth(i).locator("td").all_text_contents()
            assert row[1:3] == [
                f"{float(scores[period, k][m]):.4f}" for m in ["nse", "kge"]
            ]
    for group in ["all", "prior", "fortran", "pair"]:
        t.click(f'[data-series="{group}"]')
        for d in ["2005-05-19", "1997-01-01", "2005-12-31", "2017-01-08", "2021-10-24"]:
            t.click(f'[data-day="{d}"]')
            assert d in t.locator("#read").inner_text()
    t.click("#reset")
    t.press("#curve", "ArrowRight")
    assert "01-01" in t.locator("#read").inner_text()
    t.select_option("#pool", "Apr-Jul")
    assert t.locator("#floods tr").count() == 4
    with t.expect_download() as dl:
        t.click("#download")
    assert len(dl.value.path().read_text().splitlines()) == 16072
    t.set_viewport_size({"width": 390, "height": 880})
    t.wait_for_timeout(200)
    assert t.evaluate("document.documentElement.scrollWidth<=390")
    assert not errors, errors
    print(
        browser.version,
        "offline OK. All calibrated scores, events, views, keyboard, CSV and mobile.",
    )
    browser.close()
