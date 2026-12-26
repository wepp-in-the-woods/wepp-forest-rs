"""Exercise the standalone and served reports at desktop and mobile widths."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 940}, offline=offline)
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda ex: errors.append(str(ex)))
    page.on("requestfailed", lambda req: errors.append(req.url))
    page.goto(url)
    f = page.locator
    assert not errors, errors
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    assert "317 / 673" in f("#cards").inner_text()
    assert "43.00" in f("#scores").inner_text()
    assert "0.2402" in f("#seasons").inner_text()
    assert "2025-04-01" == f("#date").inner_text()
    assert "2.752 m" in f("#readout").inner_text()
    f("#day").press("End")
    assert "691.2 mm" in f("#readout").inner_text()
    f("#plot").hover(position={"x": 54, "y": 100})
    assert f("#date").inner_text() == "2025-03-29"
    f("#unit").select_option("change")
    f("#day").press("Home")
    assert f("#readout").inner_text().count("0.000 m") == 4
    f("#day").press("ArrowRight")
    assert f("#date").inner_text() == "2025-03-30"
    f("#jump").press("Enter")
    assert f("#date").inner_text() == "2025-04-01"
    for site in ["848", "724", "809", "784", "all"]:
        f("#site").select_option(site)
        f("#scope").select_option(site)
        for group in ["cold", "all", "within", "both"]:
            f("#group").select_option(group)
            assert f("#event option").count() == int(
                f("#count").inner_text().split()[0]
            )
            assert page.evaluate("document.body.scrollWidth<=innerWidth")
            for panel in ["scores", "plot", "height", "water", "seasons"]:
                assert "NaN" not in f("#" + panel).inner_html()
    assert "42 / 85" in f("#cards").inner_text()
    f("#event").select_option("0")
    f("#next").click()
    assert f("#event").input_value() == "1"
    f("#prev").click()
    f("#worse").click()
    assert page.evaluate(
        "Math.abs(eventRow.strain_end-eventRow.obs_end)>Math.abs(eventRow.creep_end-eventRow.obs_end)"
    )
    f("summary").click()
    assert "5.47" in f("#counter").inner_text()
    f("#example").press("Enter")
    for annual in (False, True):
        if annual:
            f("#winter").click()
            f("#siteYear").select_option("848")
            f("#wy").select_option("1984")
            assert f("#day").get_attribute("max") == "365"
            assert "1984" in f("#date").inner_text()
        with page.expect_download() as task:
            f("#export").click()
        with task.value.path().open() as stream:
            rows = list(csv.DictReader(stream))
        if annual:
            assert (
                len(rows) == 366
                and rows[-1]["date"] == "1984-09-30"
                and rows[0]["site"] == "848"
            )
            assert all(r["obs_m"] == "" for r in rows)
        else:
            assert len(rows) == 9 and rows[-1]["date"] == "2025-04-06"
            assert (
                float(rows[-1]["obs_m"]) == 2.2606
                and float(rows[-1]["strain_m"]) == 2.24691
            )
    f("#sequence").click()
    assert f("#date").inner_text() == "2025-04-01"
    if not offline:
        assert f("a.brand").get_attribute("href") == "../package.md.html"
        for href in ["README.md.html", "../mixing/mixing.html", "../package.md.html"]:
            assert page.request.get(
                f('a[href="' + href + '"]').first.evaluate("a=>a.href")
            ).ok
    assert not errors, errors
    page.close()
    print(width, url, "OK")


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for url in [
            Path(__file__).resolve().with_name("surface.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(b, url, width)
        b.close()
