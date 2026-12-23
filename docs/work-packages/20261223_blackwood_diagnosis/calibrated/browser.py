"""Check the standalone calibrated report with network access disabled."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path("results")
with (root / "scores.csv").open() as f:
    scores = {(r["period"], r["model"]): r for r in csv.DictReader(f)}
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        executable_path=sys.argv[1] if len(sys.argv) > 1 else None,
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
    t.goto((root / "three.html").resolve().as_uri())
    assert not errors, errors
    t.screenshot(path="three.png")
    for period in t.locator("#period option").evaluate_all(
        "(options)=>options.map(e=>e.value)"
    ):
        t.select_option("#period", period)
        for i, k in enumerate(["F", "S", "D"]):
            row = t.locator("#scores tr").nth(i).locator("td").all_text_contents()
            assert row[1:3] == [
                f"{float(scores[period, k][m]):.4f}" for m in ["nse", "kge"]
            ]
    for group in ["all", "port", "rust", "pair"]:
        t.click(f'[data-series="{group}"]')
        for d in ["2005-05-19", "1997-01-01", "2005-12-31", "2017-01-08", "2021-10-24"]:
            t.click(f'[data-day="{d}"]')
            assert d in t.locator("#read").inner_text()
    t.click('[data-day="2022-12-31"]')
    t.press("#curve", "ArrowLeft")
    assert "2022-12-30" in t.inner_text("#read")
    t.click("#reset")
    t.press("#curve", "ArrowRight")
    assert "01-01" in t.locator("#read").inner_text()
    t.select_option("#pool", "Apr-Jul")
    assert t.locator("#floods tr").count() == 3
    for window in [
        "Nov-Dec",
        "year",
        "Apr-Jul",
        "1997-01-01",
        "2005-12-31",
        "2017-01-08",
        "2018-04-07",
        "2021-10-24",
    ]:
        t.select_option("#source", window)
        assert t.locator("#balance tr").count() == 3
    t.select_option("#pool", "Nov-Dec")
    assert t.locator("#floods tr").count() == 3
    for n in ["20", "50"]:
        t.select_option("#limit", n)
        assert t.locator("#rest tr").count() == 6
        assert "NaN" not in t.locator("main").inner_html()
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
