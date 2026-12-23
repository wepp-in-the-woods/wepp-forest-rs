"""Manual checks for the standalone watershed report and the Pages build."""

import csv
import functools
import http.server
import math
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def download(page, button="#export"):
    with page.expect_download() as pending:
        page.click(button)
    with pending.value.path().open() as f:
        return list(csv.DictReader(f))


def check(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(url)
    page.wait_for_selector("#q", timeout=15000)

    def verify():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not any(t in page.inner_text("#content") for t in ("undefined", "NaN"))
        assert page.evaluate("""Array.from(document.querySelectorAll('table')).every(table=>
        Array.from(table.rows).every(row=>row.cells.length===table.rows[0].cells.length))""")
        assert not errors, errors

    def view(name):
        page.locator(f'nav [data-view="{name}"]').press("Enter")
        verify()

    summary = download(page)
    assert [r["model"] for r in summary] == ["D", "RD", "ZD", "HD", "F"]
    with (HERE / "scores.csv").open() as stream:
        actual = {
            r["model"]: r for r in csv.DictReader(stream) if r["period"] == "daily"
        }
    for row in summary:
        assert math.isclose(
            float(row["daily_nse"]), float(actual[row["model"]]["nse"]), abs_tol=1e-11
        )
    page.select_option("#period", "half_day")
    assert len(download(page, "#values")) == 44
    page.select_option("#period", "2021")
    assert len(download(page, "#values")) == 365
    page.select_option("#mode", "S")
    assert download(page)[1]["model"] == "RS"
    page.select_option("#mode", "D")
    view("linked")
    assert "2022-04-09" in page.inner_text("#outletQRead")
    assert "ASO" in page.inner_text("#matched")

    def limit():
        return max(
            map(
                float,
                page.locator("#outletQ text[text-anchor=end]").all_text_contents(),
            )
        )

    small = limit()
    page.click('[data-line="F"]')
    assert limit() > small
    page.click('[data-line="F"]')
    assert limit() == small
    page.locator("#outletQ").press("ArrowRight")
    assert "2022-04-10" in page.inner_text("#basinSWERead")
    page.locator('[data-day="2022-03-11"]').press("Enter")
    assert "2022-03-11" in page.inner_text("#hillSWERead")
    page.click("#toEvent")
    assert page.input_value("#start") <= "2022-03-11" <= page.input_value("#end")
    view("survey")
    assert page.locator("#flights .band").count() == 3
    page.select_option("#measure", "depth")
    page.select_option("#area", "H149")
    page.select_option("#close", "prior")
    assert "260430" not in page.inner_text("#flights")
    verify()
    view("storms")
    assert "-26.5%" in page.inner_text('table[aria-label="Flood bias"]')
    assert "44.76" in page.inner_text('table[aria-label="Flood cancellation"]')
    page.locator("#flood").press("End")
    assert "1997-01-09" in page.inner_text("#floodRead")
    page.select_option("#pool", "Apr-Jul")
    page.select_option("#rank", "50")
    page.click("#stormSplit")
    assert len(download(page)) == 7
    page.select_option("#interval", "2017-01-08/2017-01-09")
    storm = download(page)
    assert len(storm) == 2
    for r in storm:
        for model in ("hp", "rst"):
            assert (
                abs(
                    float(r[model + "_rain_mm"])
                    + float(r[model + "_snow_mm"])
                    - float(r[model + "_basin_p_mm"])
                )
                < 0.0001
            )
    page.select_option("#scope", "195")
    assert download(page)[0]["phase_area"] == "195"
    page.fill("#end", "2017-01-01")
    page.locator("#end").press("Tab")
    assert page.locator("#export").is_disabled()
    view("balance")
    page.select_option("#season", "Apr-Jul")
    assert len(download(page, "#loads")) == 36 * 9
    view("locations")
    page.locator('[data-pair="809-149"]').press("Enter")
    assert "188°" in page.inner_text("#pairReason")
    page.click(".mapLink")
    assert page.input_value("#pair") == "809-149"
    page.select_option("#field", "depth")
    assert all(not r["wepp_260430"] for r in download(page))
    verify()
    if url.startswith("http"):
        for link in page.locator("#links a,.study-trail a").all():
            href = link.evaluate("a=>a.href")
            if not href.startswith("https://github.com/"):
                assert "/wepp-forest-rs/" in href and page.request.get(href).ok, href
    page.goto(url + "#locations")
    page.reload()
    page.wait_for_selector(".mapFrame")
    verify()
    page.close()
    print("Passed", width, url, flush=True)


if __name__ == "__main__":
    urls = [(HERE / "watershed.html").as_uri()]
    if len(sys.argv) > 1:
        root = Path(sys.argv[1]).resolve()
        handler = functools.partial(
            http.server.SimpleHTTPRequestHandler, directory=root.parent
        )
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        urls.append(
            f"http://127.0.0.1:{server.server_port}/{root.name}/work-packages/{HERE.parent.name}/watershed/watershed.html"
        )
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for url in urls:
            for width in [1350, 390]:
                check(browser, url, width)
        browser.close()
