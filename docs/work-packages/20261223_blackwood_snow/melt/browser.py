"""Exercise dry-spell plots, evidence filters and downloads offline and under Pages."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    p = browser.new_page(viewport={"width": width, "height": 920}, offline=offline)
    errors = []
    p.on("pageerror", lambda ex: errors.append(str(ex)))
    p.on("requestfailed", lambda req: errors.append(req.url))
    p.set_default_timeout(7500)
    p.goto(url)
    f = p.locator

    def ready():
        p.wait_for_selector("#export:enabled")
        assert p.evaluate("document.body.scrollWidth<=innerWidth")
        assert p.evaluate("rows.length===spell.hours")
        assert not errors, errors
        for k in ["plot", "cards", "monthly", "scores", "season"]:
            assert "NaN" not in f("#" + k).inner_html()

    ready()
    assert "673 spells" in f("#badge").inner_text()
    assert "14.23" in f("#scores").inner_text()
    assert "11.11" in f("#scores").inner_text()
    assert "176.13" in f("#readout").inner_text()
    assert "2022-02-14 00:00" == f("#date").inner_text()
    f("#peak").press("Enter")
    assert "2022-02-12 15:00" == f("#date").inner_text()
    assert "1.530 mm" in f("#parts").inner_text()
    f("#hour").press("ArrowLeft")
    assert "2022-02-12 14:00" == f("#date").inner_text()
    f("#plot").hover(position={"x": 50, "y": 130})
    assert "2022-01-08 00:00" == f("#date").inner_text()
    f("#window").select_option("1")
    assert "Gate closed" in f("#parts").inner_text()
    f("#display").select_option("stock")
    f("#hour").press("Home")
    f("#hour").press("ArrowRight")
    f("#raw").press("Space")
    assert "— mm" in f("#readout").inner_text()
    with p.expect_download() as task:
        f("#export").click()
    with task.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 888 and rows[-1]["hour_end_local"] == "2022-02-14 00:00"
    assert float(rows[-1]["pillow_mm"]) == 568.96
    assert round(sum(float(x["release_mm"]) for x in rows), 2) == 176.13
    assert round(sum(float(x["trial_release_mm"]) for x in rows), 2) == 76.71
    for value in [
        "724",
        "809",
        "784",
        "848",
        "strict",
        "verified_hourly",
        "at_or_below",
        "other_years",
        "common_air",
        "cold_gauge",
    ]:
        f("#sample").select_option(value)
        ready()
        assert f("#which option").count() == int(f("#badge").inner_text().split()[0])
    assert "85 spells" in f("#badge").inner_text()
    f("#which").select_option("1")
    ready()
    f("#worst").press("Enter")
    ready()
    assert p.evaluate("Math.abs(spell.feedback-spell.obs_loss)>Math.abs(spell.error)")
    f("#spike").click()
    ready()
    assert p.evaluate(
        "spell.site===784&&spell.obs_open-rows[0][0]>429&&rows[14][0]-rows[13][0]>429"
    )
    f("#ward").click()
    ready()
    assert "Ward Creek" in f("#head").inner_text()
    if not offline:
        assert f("a.brand").get_attribute("href") == "../package.md.html"
        for href in ["README.md.html", "../surface/surface.html", "../package.md.html"]:
            assert p.request.get(
                f('a[href="' + href + '"]').first.evaluate("a=>a.href")
            ).ok
    assert not errors, errors
    print(width, url, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for url in [
            Path(__file__).resolve().with_name("melt.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(b, url, width)
        b.close()
