"""Smoke-test the offline report with the available Chromium build."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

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
    t = browser.new_page(offline=True)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.on(
        "request", lambda r: None if r.url.startswith("file:") else errors.append(r.url)
    )
    t.goto(Path(sys.argv[1]).resolve().as_uri())
    assert "176.70" in t.locator("#rows").inner_text()
    t.locator("#hydro").focus()
    before = t.locator("#read").inner_text()
    t.keyboard.press("ArrowRight")
    assert before != t.locator("#read").inner_text()
    for event in ["jan97", "dec05", "jan17", "apr18", "oct21"]:
        t.select_option("#event", event)
        for rough in ["040", "100", "same"]:
            t.select_option("#rough", rough)
            for step in t.locator("#step option").evaluate_all(
                "nodes=>nodes.map(n=>n.value)"
            ):
                t.select_option("#step", step)
                assert t.locator("#rows tr").count() == 4
                assert t.locator("#splits tr").count() == 5
                assert t.locator("#hydro circle").count() == 96
                assert t.locator("#hydro path[stroke-width]").count() == 4
                assert "NaN" not in t.locator("main").inner_html()
    t.set_viewport_size({"width": 390, "height": 800})
    t.wait_for_function("document.documentElement.scrollWidth<=390")
    assert not errors, errors
    browser.close()
