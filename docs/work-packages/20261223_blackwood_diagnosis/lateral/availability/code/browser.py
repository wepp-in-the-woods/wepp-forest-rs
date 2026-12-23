"""Offline browser and CSV checks on the standalone study."""

import csv
from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
        headless=True,
        executable_path=str(
            next(
                Path.home().glob(
                    ".cache/ms-playwright/chromium_headless_shell-1217/*/chrome-headless-shell"
                )
            )
        ),
    )
    t = b.new_page(viewport={"width": 1340, "height": 1080}, offline=True)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.on(
        "request",
        lambda req: (
            None if req.url.startswith(("file:", "blob:")) else errors.append(req.url)
        ),
    )
    t.set_default_timeout(5000)
    t.goto(Path("results/availability.html").resolve().as_uri())
    assert not errors, errors
    t.screenshot(path="outlet.png")
    assert t.locator("#scores tr").count() == 5
    with open("results/scores.csv") as f:
        scores = list(csv.DictReader(f))
    for period, button in [("Apr-Jul", "#spring"), ("annual", "#all")]:
        t.click(button)
        for i, m in enumerate(["D10", "D25", "C10", "C25"]):
            ref = next(r for r in scores if r["model"] == m and r["period"] == period)
            row = t.locator("#scores tr").nth(i + 1).locator("td").all_text_contents()
            assert row[1:3] == [f"{float(ref[k]):.4f}" for k in ["nse", "kge"]], (
                ref,
                row,
            )
    for w in ["old", "new", "high", "ten", "legacy", "factorial"]:
        t.click('[data-mode="' + w + '"]')
        t.click("#event")
        assert "2005-05-19" in t.locator("#read").inner_text()
    for f in ["soil", "supply", "lateral", "liquid", "surface", "et", "deep"]:
        t.select_option("#field", f)
        t.press("#depth", "ArrowRight")
    for button, lines in [("#download", 32), ("#tracecsv", 3649)]:
        with t.expect_download() as dl:
            t.click(button)
        assert len(dl.value.path().read_text().splitlines()) == lines
    t.click("#zoom")
    t.locator("#soilview").evaluate("(e)=>e.scrollIntoView()")
    t.screenshot(path="h572.png")
    t.click("#prior")
    assert "2005-05-18 · h 14" in t.locator("#moment").inner_text()
    assert "35.151" in t.locator("#newprofile").inner_text()
    for plane in ["90 / 1", "417 / 1", "417 / 2", "572 / 1"]:
        t.select_option("#plane", plane)
        for ratio in ["25", "10"]:
            t.select_option("#ratio", ratio)
            t.click('[data-h="13"]')
            t.press("#profileGraph", "ArrowRight")
            assert "h 14" in t.locator("#moment").inner_text()
            t.click("#wide")
            t.click("#zoom")
            for field in [
                "top200",
                "lower",
                "opening",
                "input",
                "down2",
                "up2",
                "lateral",
                "request_mm",
                "available_mm",
                "surface_donor",
                "bottom_donor",
                "return",
            ]:
                t.select_option("#field2", field)
    assert "12.783" in t.locator("#newprofile").inner_text()
    assert "2.501" in t.locator("#oldprofile").inner_text()
    for source in ["C", "D"]:
        t.select_option("#source", source)
        for n in ["25", "10"]:
            t.select_option("#sr", n)
            for j in ["13", "14"]:
                t.select_option("#start", j)
                assert t.locator("#swaptable tbody tr").count() == 4
    assert "51.549" in t.locator("#swaptable").inner_text()
    t.select_option("#pool", "annual")
    t.select_option("#count", "50")
    assert t.locator("#floodtable tbody tr").count() == 7
    t.set_viewport_size({"width": 390, "height": 880})
    t.wait_for_timeout(200)
    assert t.evaluate("document.documentElement.scrollWidth<=390")
    assert not errors, errors
    print(
        b.version,
        "offline OK. Scores, 6 modes, four OFEs, two ratios, pulse swaps, field changes, keyboard, desktop/mobile, both CSV downloads.",
    )
    b.close()
