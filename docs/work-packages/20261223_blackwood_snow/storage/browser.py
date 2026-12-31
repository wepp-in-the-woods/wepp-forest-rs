"""Exercise the standalone and optionally the hosted report."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    p = browser.new_page(viewport={"width": width, "height": 950}, offline=offline)
    p.set_default_timeout(5000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("requestfailed", lambda r: errors.append(r.url))
    p.goto(url)
    f = p.locator
    assert not errors, errors
    assert "99.4" in f("#scores").inner_text()
    assert "5,591" in f("#dry").inner_text()
    f("#hide").check()
    assert f("#legend .key").count() == 3
    f("#hide").uncheck()
    f("#plot").hover(position={"x": 43, "y": 50})
    assert f("#date").inner_text() == "2021-10-01"
    f("#day").press("ArrowRight")
    assert f("#date").inner_text() == "2021-10-02"
    f("#peak").press("Enter")
    assert (
        f("#date").inner_text()
        == f("#winter tr").first.locator("td").nth(2).inner_text()
    )
    f("[data-start='2017-01-08']").press("Enter")
    assert f("#date").inner_text() == "2017-01-08"
    f("[data-start='2022-04-23']").click()
    f("#day").press("ArrowLeft")
    assert "523.24 mm" in f("#readout").inner_text()
    with p.expect_download() as download:
        f("#export").click()
    with download.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 365 and rows[-1]["date"] == "2022-09-30"
    sample = next(r for r in rows if r["date"] == "2022-05-02")
    assert sample["obs_swe_mm"] == "327.66" and sample["zero_liquid_mm"] == "0"
    assert 216 < float(sample["pore_swe_mm"]) < 217
    f("#scope").select_option("site")
    assert "105.6" in f("#scores").inner_text()
    f("#year").select_option("1984")
    assert f("#day").get_attribute("max") == "365"
    for site in ["724", "809", "784", "848"]:
        f("#site").select_option(site)
        for phase in ["rst", "hp"]:
            f("#phase").select_option(phase)
            for air in ["embedded", "daily"]:
                f("#air").select_option(air)
                for metric in ["s", "d", "r", "liq"]:
                    f("#metric").select_option(metric)
                    assert "NaN" not in f("#plot").inner_html()
                assert f("#legend .key").count() == 2
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if not offline:
        assert f("a.brand").get_attribute("href") == "../package.md.html"
        for href in [
            "README.md.html",
            "../package.md.html",
            "../retention/retention.html",
        ]:
            link = f('a[href="' + href + '"]').first
            assert p.request.get(link.evaluate("a=>a.href")).ok
    assert not errors, errors
    print(width, url, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as tools:
        browser = tools.chromium.launch()
        for url in [
            Path(__file__).resolve().with_name("storage.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(browser, url, width)
        browser.close()
