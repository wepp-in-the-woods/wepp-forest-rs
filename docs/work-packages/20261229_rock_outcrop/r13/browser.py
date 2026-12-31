"""Exercise interactive and offline access at mobile and desktop widths."""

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
    errors = []
    page = browser.new_page(
        viewport={"width": width, "height": 920}, offline=url.startswith("file:")
    )
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(8000)
    page.goto(url)
    loc = page.locator
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert (
        loc("#event option").count() == 50
        and "56.63" in loc("#hydro output").inner_text()
    )
    assert loc("#aso tbody tr").count() == 3
    assert loc("#stormloads tbody tr").count() == 36
    for name in ["years", "hydro", "winter", "loads"]:
        read = loc("#" + name + " output")
        before = read.inner_text()
        loc("#" + name + " svg").press("ArrowRight")
        assert before != read.inner_text()
        assert "NaN" not in read.inner_text()
    loc("#next").click()
    assert loc("#event").input_value() == "2005-12-31"
    loc("#res").select_option("blocks")
    assert loc("#event option").count() == 5 and loc("#times tbody tr").count() == 96
    loc("#station").press("End")
    loc("#mask").select_option("1982–2025")
    loc("#sedperiod").select_option("storms")
    loc("#quantile").select_option("0.9")
    loc("#period").select_option("Apr–Jul")
    loc("#hill").select_option("549")
    assert "Diagnostic" in loc("#producer").inner_text()
    loc("#source").select_option("PRISM")
    loc("#span").select_option("1997-01-01")
    assert "Diagnostic" not in loc("#producer").inner_text()
    assert loc("#cross tbody tr").count() == 9
    for case in ["C", "F"]:
        loc("#compare").select_option(case)
        loc("#only").uncheck()
        loc("#group").select_option("flood")
        assert loc("#limits tbody tr").count() == 250
        loc("#group").select_option("All")
        with page.expect_download() as download:
            loc("#download").click()
        with download.value.path().open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 342 and all(r["case"] == case for r in rows)
        loc("#only").check()
        assert loc("#limits tbody tr").count() == sum(r["flag"] == "true" for r in rows)
    assert not errors and "NaN" not in loc("main").inner_text(), errors
    if url.startswith("http"):
        for a in loc("header a").all():
            with urlopen(urljoin(url, a.get_attribute("href"))) as response:
                assert response.status == 200 and response.read()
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
        path = next(
            (Path.home() / ".cache/ms-playwright").glob(
                "chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"
            )
        )
        browser = p.chromium.launch(executable_path=str(path))
        for width in (390, 1280):
            check(browser, (here / "blackwood.html").as_uri(), width)
            check(
                browser,
                f"http://127.0.0.1:{server.server_port}/wepp-forest-rs/work-packages/{here.parent.name}/r13/blackwood.html",
                width,
            )
        browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
