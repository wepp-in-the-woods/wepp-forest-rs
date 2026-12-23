"""Check the copied HTML offline and via the project site prefix."""

import csv
import functools
import http.server
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
with (here / "volumes.csv").open() as f:
    expected = {
        (r["group"], r["model"]): r for r in csv.DictReader(f) if r["band"] == "total"
    }


def check(page, url, offline):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            None
            if r.url.startswith(("file:", "blob:", "http://127.0.0.1:"))
            else errors.append(r.url)
        ),
    )
    page.set_default_timeout(5000)
    page.goto(url)
    assert not errors, errors
    assert page.locator("#links").is_visible() != offline
    if not offline:
        for link in page.locator("#links a").all():
            target = link.evaluate("e=>e.href")
            assert "/wepp-forest-rs/" in target and page.request.get(target).ok
    assert "2002-11-08" in page.inner_text("#readout")
    assert "10.413" in page.inner_text("#rows")
    if offline:
        page.screenshot(
            path=f"drainage-{page.viewport_size['width']}.png", full_page=True
        )
    for chart in ["#flow", "#source"]:
        page.click('[data-day="2002-11-08"]')
        page.focus(chart)
        page.keyboard.press("ArrowRight")
        assert "2002-11-09" in page.inner_text("#readout")
        page.locator(chart).click()
        assert "2002-11-09" not in page.inner_text("#readout")
    for field in page.locator("#path option").evaluate_all("els=>els.map(x=>x.value)"):
        page.select_option("#path", field)
        assert page.locator("#source path[stroke-dasharray]").count() == (
            2 if field in ("bottom", "upper", "sole") else 3
        )
        assert "NaN" not in page.inner_html("#source")
    assert "11250.0" in page.inner_text("#depthRows")
    page.select_option("#profile", "572-1")
    assert "16.6×" in page.inner_text("#depthRows") and "100.8" in page.inner_text(
        "#depthRows"
    )
    page.select_option("#year", "1995")
    assert "1995" in page.inner_text("#readout")
    for mask, case in zip(
        ["obs20", "any20", "obs50", "any50", "clean", "all"],
        ["outside", "outside_all", "outside50", "outside_all50", "unflagged", "season"],
        strict=True,
    ):
        page.select_option("#mask", mask)
        for i, k in enumerate("FSD"):
            row = page.locator("#totals tr").nth(i).locator("td").all_text_contents()
            ref = expected[case, k]
            assert row[1] == ref["days"]
            assert row[2:6] == [
                f"{float(ref[x + '_m3']) / 1e6:.2f}"
                for x in ["gauge", "outlet", "gap", "lateral"]
            ]
    page.select_option("#clock", "precip")
    assert "75 spells" in page.inner_text("#spells")
    page.click('[data-day="2005-12-31"]')
    with page.expect_download() as pending:
        page.click("#download")
    with pending.value.path().open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 61 and rows[-1]["date"] == "2005-12-31"
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    page.close()


with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    root = Path(temp)
    (root / "wepp-forest-rs").symlink_to(here.parents[3])
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(http.server.SimpleHTTPRequestHandler, directory=temp),
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    browser = p.chromium.launch(
        executable_path=sys.argv[1] if len(sys.argv) > 1 else None
    )
    for width in [1320, 390]:
        for offline in [True, False]:
            url = (
                (here / "drainage.html").as_uri()
                if offline
                else f"http://127.0.0.1:{server.server_port}/wepp-forest-rs/docs/work-packages/{here.parent.name}/drainage/drainage.html"
            )
            check(
                browser.new_page(
                    viewport={"width": width, "height": 960}, offline=offline
                ),
                url,
                offline,
            )
    browser.close()
    server.shutdown()
print("Verified offline and mounted reports at both widths")
