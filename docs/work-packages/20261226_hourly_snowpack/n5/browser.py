"""Manual offline and Pages checks after building the report."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

local = Path(__file__).with_name("transfer.html").resolve().as_uri()


def check(browser, url, w):
    pg = browser.new_page(viewport={"width": w, "height": 920})
    errors = []
    pg.on("pageerror", lambda error: errors.append(str(error)))
    if url == local:
        pg.context.set_offline(True)
    pg.set_default_timeout(20000)
    loc = pg.locator
    result = pg.goto(url)
    assert url == local or result.ok
    pg.wait_for_function('document.querySelectorAll("canvas").length===7')
    assert not errors, errors
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert "0.876" in loc("#fit").inner_text()
    assert "ASO footprint" in loc("#curves").inner_text()
    assert "291.1" in loc("#grid").inner_text()
    assert "59.9" in loc("#grid").inner_text()
    assert "SNOTEL" in loc("#siteChart").inner_text()
    assert loc("#siteTable tbody tr").count() == 9
    print("checked", url[:12], w, loc("#finding").inner_text(), flush=True)
    pg.screenshot(path=str(Path(sys.argv[1]) / f"n5-{w}.png"))
    loc("#curves canvas").first.press("ArrowRight")
    assert "2021-10-02" in loc("#curves .readout").first.inner_text()
    loc("#curves canvas").first.click()
    assert "2021-10-02" not in loc("#curves .readout").first.inner_text()
    loc("#native").check()
    assert "wepp_260430" in loc("#curves").inner_text()
    loc("#storm").select_option("2018-04-07")
    assert "31.23" in loc("#stormTable").inner_text()
    loc("#jump").click()
    assert loc("#measure").input_value() == "snow"
    with pg.expect_download() as dl:
        loc("#csv").click()
    rows = dl.value.path().read_text().splitlines()
    assert len(rows) == 22 and "D-both_snow" in rows[0] and "2018-04-07" in rows[9]
    loc("#surveyField").select_option("depth")
    assert "1.192" in loc("#flights .readout").inner_text()
    loc("#interval").select_option("2022-04-10/2022-05-14")
    assert "310.7" in loc("#retention").inner_text()
    loc("#station").select_option("428")
    pg.wait_for_function(
        "document.querySelector('#siteChart').innerText.includes('CSS Lab')"
    )
    loc("#wy").select_option("2020")
    pg.wait_for_function(
        "document.querySelector('#siteChart').innerText.includes('2019-10-01')"
    )
    loc("#period").select_option("validation")
    pg.wait_for_function("document.querySelector('#fit').innerText.includes('0.746')")
    assert loc("#stormPanel").is_hidden() and loc("#snow").is_hidden()
    loc("#mode").select_option("S")
    pg.wait_for_function("document.querySelector('#fit').innerText.includes('0.758')")
    loc("#candidate").select_option("phase")
    pg.wait_for_function(
        "document.querySelector('#finding').innerText.includes('H–P only')"
    )
    loc("#step").select_option("month")
    loc("#selection").select_option("measured")
    loc("#period").select_option("fit")
    pg.wait_for_function("document.querySelector('#start').value==='1990-10-01'")
    assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if url != local and w == 1360:
        for link in loc("a").all():
            path = link.get_attribute("href")
            if path.startswith(
                "https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/"
            ):
                # The site supplies a revision link. Local commits are unpublished.
                assert path.endswith(
                    "/docs/work-packages/20261226_hourly_snowpack/n5/transfer.html"
                )
            elif path.startswith("#"):
                assert loc(path).count() == 1
            else:
                assert pg.request.get(link.evaluate("a=>a.href")).ok, path
    assert not errors, errors
    pg.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    for url in [local, *sys.argv[2:]]:
        for width in [1360, 390]:
            check(b, url, width)
    b.close()
