"""Exercise both file and Pages reports in Chromium."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    p = browser.new_page(viewport={"width": width, "height": 920}, offline=offline)
    p.set_default_timeout(8000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("requestfailed", lambda r: errors.append(r.url))
    p.goto(url)
    f = p.locator

    def ready():
        p.wait_for_selector("#export:enabled")

    ready()
    assert "1.372 m" in f("#values").inner_text()
    assert "Viscous" in f("#common").inner_text()
    assert "0.241" in f("#table").inner_text()
    base = f("#experiment").inner_text()
    assert "2452 Pa" in base
    for tag in ["mass", "rho", "ice", "wet"]:
        f("#" + tag).press("ArrowRight")
        assert f("#experiment").inner_text() != base
        f("#reset").click()
        assert f("#experiment").inner_text() == base
    assert "51.7" in f("#months").inner_text()
    assert "0.382" in f("#table").inner_text()
    f("#plot").hover(position={"x": 47, "y": 60})
    assert f("#date").inner_text() == "2021-10-01"
    f("#day").press("ArrowRight")
    assert f("#date").inner_text() == "2021-10-02"
    f("#peak").press("Enter")
    assert f("#date").inner_text() == "2022-03-13"
    f("#heat").hover(position={"x": 47, "y": 40})
    assert f("#date").inner_text() == "2021-10-01"
    f("#jump").press("Enter")
    ready()
    p.wait_for_function("document.querySelector('#date').textContent==='2019-02-26'")
    assert f("#site").input_value() == "784" and f("#arm").input_value() == "pore"
    assert "Held liquid" in f("#heatValues").inner_text()
    f("#scope").select_option("site")
    assert "Palisades" in f("#topline").inner_text()
    f("#year").select_option("1984")
    ready()
    assert f("#day").get_attribute("max") == "365"
    with p.expect_download() as download:
        f("#export").click()
    with download.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
    assert (
        len(rows) == 366
        and rows[0]["date"] == "1983-10-01"
        and rows[-1]["date"] == "1984-09-30"
    )
    assert any(r["creep_ice_c"] and float(r["creep_ice_c"]) < 0 for r in rows)
    for site, metric, phase, air in [
        ("724", "2", "rst", "embedded"),
        ("848", "0", "hp", "daily"),
        ("809", "1", "rst", "daily"),
    ]:
        for k, v in [
            ("site", site),
            ("metric", metric),
            ("phase", phase),
            ("air", air),
        ]:
            f("#" + k).select_option(v)
            ready()
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for chart in ["#plot", "#heat"]:
            assert "NaN" not in f(chart).inner_html()
    if not offline:
        assert f("a.brand").get_attribute("href") == "../package.md.html"
        for href in [
            "README.md.html",
            "../compaction/compaction.html",
            "../package.md.html",
        ]:
            assert p.request.get(
                f('a[href="' + href + '"]').first.evaluate("a=>a.href")
            ).ok
    assert not errors, errors
    print(url, width, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as tools:
        browser = tools.chromium.launch()
        for url in [
            Path(__file__).resolve().with_name("load.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(browser, url, width)
        browser.close()
