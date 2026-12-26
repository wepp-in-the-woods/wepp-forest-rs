"""Offline and Pages smoke tests for both screen sizes."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    p = browser.new_page(viewport={"width": width, "height": 960}, offline=offline)
    p.set_default_timeout(5000)
    errors = []
    p.on("pageerror", lambda exc: errors.append(str(exc)))
    p.on("requestfailed", lambda r: errors.append(r.url))
    p.goto(url)
    f = p.locator
    assert not errors, errors
    assert p.evaluate("document.body.scrollWidth<=innerWidth")
    assert f("#number").inner_text() == "673"
    assert f("#first").inner_text() == "14.68 cm"
    assert f("#second").inner_text() == "10.15 cm"
    assert "486 improved" in f("#better").inner_text()
    assert f("#daily tr").count() == 7
    assert f("#date").inner_text() == "2025-04-01"
    assert "2.840 m" in f("#readout").inner_text()
    f("#day").press("End")
    assert f("#date").inner_text() == "2025-04-06"
    assert "691.17 mm" in f("#details").inner_text()
    f("#plot").hover(position={"x": 55, "y": 50})
    assert f("#date").inner_text() == "2025-03-29"
    f("#day").press("ArrowRight")
    assert f("#date").inner_text() == "2025-03-30"
    f("#raw").press("Space")
    assert f("#plot polyline").count() == 4
    f("#transition").press("Enter")
    assert f("#date").inner_text() == "2025-04-01"
    with p.expect_download() as downloaded:
        f("#export").click()
    with downloaded.value.path().open() as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 9 and rows[-1]["date"] == "2025-04-06"
    assert rows[0]["stage"] == "open" and rows[3]["stage"] == "gain"
    assert (
        float(rows[-1]["obs_swe_mm"]) == 1092.2
        and float(rows[-1]["obs_depth_m"]) == 2.2606
    )
    base = f("#focus").inner_text()
    f("#scatter").click(position={"x": 50, "y": 50})
    assert f("#focus").inner_text() != base
    for site in ["848", "809", "724", "784", "all"]:
        f("#site").select_option(site)
        f("#dailySite").select_option(site)
        assert f("#daily tr").count() == 7
        for mode in ["all", "cold", "within", "both"]:
            f("#filter").select_option(mode)
            assert f("#event option").count() == int(f("#number").inner_text())
            for key in ["#plot", "#scatter", "#results", "#daily"]:
                assert "NaN" not in f(key).inner_html()
            assert "—" not in f("#results").inner_text()
    assert f("#number").inner_text() == "85"
    assert f("#second").inner_text() == "5.47 cm"
    f("#event").select_option("0")
    f("#next").press("Enter")
    assert f("#event").input_value() == "1"
    f("#prev").press("Enter")
    assert f("#event").input_value() == "0"
    f("#worse").click()
    assert p.evaluate("stat(current)[2][1]>stat(current)[2][0]")
    f("#example").press("Enter")
    assert f("#focus").inner_text() == base
    if not offline:
        assert f("a.brand").get_attribute("href") == "../package.md.html"
        for href in ["README.md.html", "../load/load.html", "../package.md.html"]:
            assert p.request.get(
                f('a[href="' + href + '"]').first.evaluate("a=>a.href")
            ).ok
    assert not errors, errors
    print(width, url, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for url in [
            Path(__file__).resolve().with_name("mixing.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(browser, url, width)
        browser.close()
