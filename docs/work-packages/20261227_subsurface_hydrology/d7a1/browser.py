"""Manual browser check of D7a1 offline and under the project path."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, report, out, width, url):
    p = browser.new_page(viewport={"width": width, "height": 920})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    if url.startswith("file:"):
        p.context.set_offline(True)
    response = p.goto(url + "#balance")
    assert url.startswith("file:") or response.ok
    p.wait_for_function(
        "document.querySelector('#loading').hidden || document.querySelector('#loading').innerText.includes('Unable')"
    )
    assert not errors, errors
    loc = p.locator
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert loc(".plot svg").count() == 6
    assert loc("#shares tbody tr").count() == 5
    p.screenshot(path=str(out / f"groundwater-{width}.png"))
    loc("#sample").select_option("12")
    loc("#measure").select_option("base_pct")
    assert "Sealed" in loc("#panelTable").inner_text()
    loc("#conductivity svg").press("Home")
    assert "0.05" in loc("#conductivity .reading").inner_text()
    assert "0.031" in loc("#rateText").inner_text()
    loc("#rate").press("Home")
    assert "69.0 days" in loc("#memory").inner_text()
    loc("#rate").press("End")
    assert "6.6 days" in loc("#memory").inner_text()
    loc("#rate").press("ArrowLeft")
    assert "0.099" in loc("#rateText").inner_text()
    loc("#reset").press("Enter")
    assert "0.040" in loc("#rateText").inner_text()
    assert "0.040" in loc("#screen .reading").inner_text()
    loc("#pulse svg").press("Home")
    assert "0.400" in loc("#pulse .reading").inner_text()
    loc("#pulse svg").press("ArrowRight")
    assert "0.384" in loc("#pulse .reading").inner_text()
    loc("#cycle svg").hover()
    loc("#release").screenshot(path=str(out / f"pulse-{width}.png"))
    with (report.parent / "results.csv").open() as f:
        scores = list(csv.DictReader(f))
    for period in ("1989–2005", "1980–2025"):
        loc("#period").select_option(period)
        rows = [r for r in scores if r["period"] == period]
        for row, source in zip(
            loc("#scoreTable tbody tr").all()[:-1], rows, strict=True
        ):
            assert row.locator("td").all_text_contents()[1:4] == [
                f"{float(source[k]):.4f}" for k in ("joint", "nse", "kge")
            ]
    assert loc("#parts tbody tr").count() == 12
    loc("#model").select_option("Survey")
    assert "Survey" in loc("#flow .reading").inner_text()
    loc("#model").select_option("B010")
    loc("#window").select_option("summer")
    loc("#year").select_option("2001")
    loc("#flow svg").press("Home")
    assert "2001-08-01" in loc("#flow .reading").inner_text()
    loc("#window").select_option("daily")
    loc("#flow svg").press("End")
    assert "2001-12-31" in loc("#flow .reading").inner_text()
    loc("#stormModel").select_option("B020")
    loc("#event").select_option("2017-01-08")
    assert "47.22" in loc("#stormStats").inner_text()
    assert "0.020" in loc("#hydro .reading").inner_text()
    with p.expect_download() as dl:
        loc('[data-csv="sweep"]').click()
    with dl.value.path().open() as f:
        assert len(list(csv.DictReader(f))) == 273
    if url.startswith("http"):
        for link in loc("a[href]").evaluate_all("nodes=>nodes.map(n=>n.href)"):
            if link.startswith("http://127.0.0.1"):
                assert p.request.get(link).ok, link
    assert not errors, errors
    print(width, url, "passed", flush=True)
    p.close()


if __name__ == "__main__":
    report = Path(__file__).resolve().with_name("groundwater.html")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for url in (report.as_uri(), *sys.argv[2:]):
            for width in (1360, 390):
                check(browser, report, Path(sys.argv[1]), width, url)
        browser.close()
