"""Check the R15 controls, downloads and local navigation in Chromium."""

import csv
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urljoin
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 900}, offline=offline)
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    loc = page.locator
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert loc("#bars .bar").count() == 9
    assert "4,218.3" in loc("#bars .bar").first.inner_text()
    for measure in ("recharge", "sediment", "episodes", "misses"):
        loc("#measure").select_option(measure)
        assert loc("#bars .bar").count() == 8
        if measure == "sediment":
            assert (
                "5,713" in loc("#bars").inner_text()
                or "5,714" in loc("#bars").inner_text()
            )
    assert loc("#results tr").count() == 36
    loc("#jan").focus()
    page.keyboard.press("Enter")
    assert (
        loc("#results tr").count() == 7 and "139.6021" in loc("#results").inner_text()
    )
    assert loc("#find").evaluate("e=>e===document.activeElement")
    loc("#reset").click()
    loc("#variant").select_option("F")
    loc("#group").select_option("half-hour")
    assert loc("#results tr").count() == 4
    loc("#find").fill("never")
    assert loc("#save").is_disabled()
    loc("#reset").click()
    for case in ("C", "F"):
        loc("#variant").select_option(case)
        with page.expect_download() as download:
            loc("#save").click()
        with download.value.path().open() as stream:
            actual = list(csv.DictReader(stream))
        with Path(__file__).with_name("exceptions.csv").open() as stream:
            expected = [r for r in csv.DictReader(stream) if r["case"] == case]
        assert actual == expected
    loc("#scope").select_option("")
    assert loc("#results tr").count() == 342
    loc("#scope").select_option("False")
    assert loc("#results tr").count() == 306
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if not offline:
        for anchor in loc("header a, main a").all():
            href = anchor.get_attribute("href")
            if not href.startswith("#"):
                with urlopen(urljoin(url, href)) as r:
                    assert r.status == 200 and r.read()
    assert not errors, errors
    print(width, url, "OK")
    page.close()


def main():
    here = Path(__file__).resolve().parent
    handler = partial(SimpleHTTPRequestHandler, directory=sys.argv[1])
    with (
        ThreadingHTTPServer(("127.0.0.1", 0), handler) as server,
        sync_playwright() as p,
    ):
        Thread(target=server.serve_forever, daemon=True).start()
        binary = next(
            (Path.home() / ".cache/ms-playwright").glob(
                "chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"
            ),
            None,
        )
        browser = p.chromium.launch(executable_path=str(binary) if binary else None)
        for width in (390, 1280):
            check(browser, (here / "review.html").as_uri(), width)
            check(
                browser,
                f"http://127.0.0.1:{server.server_port}/wepp-forest-rs/work-packages/{here.parent.name}/r15/review.html",
                width,
            )
        browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
