"""Manual S13 browser checks on the Pages build and standalone artifact."""

import csv
import functools
import http.server
import itertools
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def download(page, button="#export"):
    with page.expect_download() as pending:
        page.click(button)
    with pending.value.path().open() as stream:
        return list(csv.DictReader(stream))


def check_storage(page):
    page.locator('nav [data-view="storage"]').press("Enter")
    assert page.locator("#flights .band").count() == 3
    april = page.locator("#flights .band").nth(1)
    assert all(v in april.inner_text() for v in ("291.14", "18.27", "14.76", "-272.87"))
    assert "20:15 and 21:15" in page.inner_text("#peaks")
    assert "+192.11" in page.inner_text("#change")
    page.select_option("#clock", "earlier")
    assert "+58.31" in page.inner_text("#change")
    page.select_option("#gridStorm", "2018-04-06")
    assert "08:45" in page.inner_text("#peaks")
    page.select_option("#clock", "later")
    assert "-58.40" in page.inner_text("#change")
    page.select_option("#budgetMode", "F")
    assert "327.81" in page.inner_text('table[aria-label="2022 water budget"]')
    page.select_option("#quantity", "depth")
    assert all(v in april.inner_text() for v in ("0.596", "0.052", "—"))
    page.select_option("#quantity", "positive")
    assert "93.76" in april.inner_text()
    page.select_option("#quantity", "swe")
    page.select_option("#close", "prior")
    assert "30.04" in april.inner_text()
    page.select_option("#close", "first")
    assert "21.75" in april.inner_text()
    page.select_option("#close", "last")
    page.select_option("#area", "above_or_at_2300")
    assert "468.18" in april.inner_text()
    for group in page.locator("#area option").evaluate_all("a=>a.map(o=>o.value)"):
        page.select_option("#area", group)
        assert "NaN" not in page.inner_html("#content")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    for button, source in [
        ("export", "comparison"),
        ("waterCSV", "balance"),
        ("peaksCSV", "peaks"),
        ("coverageCSV", "coverage"),
    ]:
        actual = download(page, "#" + button)
        with (HERE / f"spatial/{source}.csv").open() as stream:
            for a, b in zip(actual, csv.DictReader(stream), strict=True):
                assert a.keys() == b.keys()
                for key in b:
                    assert a[key] == b[key] or float(a[key]) == float(b[key])


def check_linked(page):
    page.wait_for_selector("#basinSWE")
    assert "Apr 9, 2022" in page.inner_text("#focusDate")
    assert all(
        x in page.inner_text("#matched") for x in ("291.14", "206.45", "18.27", "14.76")
    )
    page.locator("#siteSWE").press("ArrowRight")
    for chart in ("basinSWE", "siteSWE", "outletQ"):
        assert "2022-04-10" in page.inner_text("#" + chart + "Read")
    page.locator("#outletQ").press("Home")
    assert "2021-10-01" in page.inner_text("#basinSWERead")
    page.locator('[data-day="2022-05-14"]').click()
    assert "413.63" in page.inner_text("#matched")
    rows = download(page)
    assert len(rows) == 365
    april = next(r for r in rows if r["date"] == "2022-04-09")
    assert round(float(april["matched_hp_mm"]), 2) == 206.45
    assert round(float(april["hill_hp_mm"]), 2) == 52.30
    assert round(float(april["station_swe_mm"]), 2) == 297.18
    page.locator('[data-year="2017"]').press("Enter")
    assert page.locator("[data-day]").count() == 5
    page.select_option("#span", "winter")
    page.locator('[data-day="2017-01-08"]').click()
    page.click("#toEvent")
    page.select_option("#stormChoice", "2017-01-08/2017-01-08")
    for mode in "DS":
        page.select_option("#trialMode", mode)
        row = download(page, "#eventCSV")[0]
        assert float(row["legacy_snow_mm"]) == 0
        assert round(float(row["hp_snow_mm"]), 2) == 81.36
        assert round(float(row["hp_rain_mm"]), 2) == 110.75
        assert float(row["basin_hp_liquid_mm"]) == 0
    page.select_option("#trialMode", "D")
    page.select_option("#stormChoice", "2018-04-06/2018-04-08")
    daily = download(page)
    assert len(daily) == 3
    assert round(sum(float(r["hp_snow_mm"]) for r in daily), 2) == 1.19
    page.select_option("#scope", "H417")
    assert download(page, "#eventCSV")[0]["area"] == "H417"
    page.fill("#eventStart", "2018-04-09")
    assert page.locator('[role="alert"]').is_visible()
    page.fill("#eventEnd", "2018-04-10")
    assert len(download(page)) == 2
    page.select_option("#scope", "basin")
    spells = download(page, "#allSpells")
    assert spells[0]["start"] == "1982-01-01"
    assert all(a["end"] < b["start"] for a, b in itertools.pairwise(spells))
    page.locator("[data-spell]").first.press("Enter")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")


def check_trial(page):
    page.locator('nav [data-view="outlet"]').press("Enter")
    page.wait_for_selector("#trialQ")
    assert page.input_value("#trialMode") == "D"
    page.locator("#trialQ").press("Home")
    assert "Oct" in page.inner_text("#trialQRead")
    page.locator("#trialQ").press("ArrowRight")
    assert "Nov" in page.inner_text("#trialQRead")
    page.locator('[data-line="S"]').press("Enter")
    assert not page.locator("#trialQ path[stroke-dasharray='5 6']").count()
    page.locator('[data-line="S"]').press("Enter")
    page.select_option("#trialPeriod", "2017")
    with (HERE / "basin/daily.csv").open() as source:
        actual = [r for r in csv.DictReader(source) if r["date"].startswith("2017")]
    for m in "DS":
        page.select_option("#trialMode", m)
        for a, b in zip(download(page), actual, strict=True):
            assert a["date"] == b["date"]
            assert float(a["harder_pomeroy_hourly"]) == float(b["H" + m])
    assert len(download(page, "#scoresCSV")) == 50
    page.click('nav [data-view="survey"]')
    flights = page.locator("#flights .band")
    assert flights.count() == 3
    for m in "DS":
        page.select_option("#trialMode", m)
        with (HERE / "basin/grids.csv").open() as source:
            ref = list(csv.DictReader(source))
        assert len(download(page)) == len(ref) == 144
        for i, flight in enumerate(
            r
            for r in ref
            if r["source"] == "ASO" and r["group"] == "all" and r["end"] == r["close"]
        ):
            assert f"{float(flight['H' + m]):.2f}" in flights.nth(i).inner_text()
    page.select_option("#area", "above_or_at_2300")
    page.select_option("#close", "prior")
    page.select_option("#quantity", "depth")
    assert "—" in flights.nth(1).inner_text()
    page.select_option("#area", "all")
    page.select_option("#close", "last")
    page.select_option("#quantity", "swe")
    page.click('nav [data-view="site"]')
    page.select_option("#trialYear", "2017")
    page.locator("#trialPack").press("End")
    assert "2017-09-30" in page.inner_text("#trialPackRead")
    assert len(download(page, "#stationCSV")) == 35
    assert "104" in page.inner_text(
        'table[aria-label="Daily SWE change on matched dates"]'
    )
    for sample in ["common", "common_V"]:
        page.select_option("#trialSample", sample)
        assert "NaN" not in page.inner_html("#comparison")
    page.select_option("#trialStock", "depth")
    assert all(r["wepp_260430"] == "" for r in download(page))
    page.click('nav [data-view="storms"]')
    page.select_option("#trialStorm", "2005-12-31")
    assert "37.94" in page.inner_text('table[aria-label="Daily storm flow"]')
    page.select_option("#trialStorm", "2018-04-06")
    page.select_option("#trialPool", "Apr-Jul")
    page.select_option("#clock", "earlier")
    assert len(download(page, "#floodCSV")) == 30
    page.select_option("#clock", "later")
    page.click('nav [data-view="balance"]')
    assert len(download(page, "#sedCSV")) == 5
    assert len(download(page, "#auditCSV")) == 34
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.click('nav [data-view="linked"]')


def check(page, url, offline, is_trial=False):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on(
        "request",
        lambda r: (
            None
            if r.url.startswith(("file:", "http://127.0.0.1:", "blob:"))
            else errors.append(r.url)
        ),
    )
    page.set_default_timeout(8000)
    page.goto(url)
    page.wait_for_selector("#basinSWE" if is_trial else "#hydro")
    assert page.locator("#links").is_visible() != offline
    if not offline:
        for link in page.locator("#links a").all():
            href = link.evaluate("a=>a.href")
            assert "/wepp-forest-rs/" in href and page.request.get(href).ok
        assert "package.md.html" in page.locator(".study-trail a").nth(1).get_attribute(
            "href"
        )
    if is_trial:
        check_linked(page)
        check_trial(page)
        assert not errors, errors
        page.close()
        return
    assert "204.02" in page.inner_text("main")
    page.focus("#hydro")
    page.keyboard.press("Home")
    assert "Oct" in page.inner_text("#hydroRead")
    page.keyboard.press("ArrowRight")
    assert "Nov" in page.inner_text("#hydroRead")
    page.click('[data-line="S"]')
    assert not page.locator("#hydro path[stroke-dasharray='5 6']").count()
    page.click('[data-line="S"]')
    assert page.locator("#hydro path[stroke-dasharray='5 6']").count()
    assert "wepp_260430" in page.inner_text("#hydroRead")
    page.locator('[data-line="F"]').press("Enter")
    assert not page.locator("#hydro path[stroke-dasharray='1 5']").count()
    page.locator('[data-line="F"]').press("Enter")
    assert page.locator("#hydro path[stroke-dasharray='1 5']").count()
    page.locator("summary").filter(has_text="Fortran snow balance").click()
    with (HERE / "forest/gaps.csv").open() as source:
        assert download(page, "#gapCSV") == list(csv.DictReader(source))
    page.select_option("#period", "2017")
    q = download(page)
    assert len(q) == 365 and q[7]["date"] == "2017-01-08"
    with (
        HERE.parent / "20261223_blackwood_diagnosis/calibrated/daily.csv"
    ).open() as source:
        expected = [r for r in csv.DictReader(source) if r["date"].startswith("2017")]
    for a, b in zip(q, expected, strict=True):
        for dst, src in [
            ("USGS_m3_s", "obs"),
            ("distributed_m3_s", "D"),
            ("standard_m3_s", "S"),
            ("wepp_260430_m3_s", "F"),
        ]:
            assert abs(float(a[dst]) - float(b[src])) < 1e-12
        assert a["F_peak_flag"] == b["F_flag"].lower()
    page.click('[data-pair="848-195"]')
    assert "386.80" in page.inner_text("#content")
    assert float(download(page)[-1]["F_peak"]) == 257.79
    assert "42 / 43" in page.inner_text("#content")
    for site in page.locator("#pair option").evaluate_all("a=>a.map(o=>o.value)"):
        page.select_option("#pair", site)
        assert "NaN" not in page.inner_html("#content")
    assert len(download(page)) == 41
    page.select_option("#pair", "848-195")
    page.locator("#pack").press("Home")
    page.locator("#expand").press("Enter")
    assert page.input_value("#wy") == "1983"
    page.select_option("#measure", "depth")
    assert "No paired measurements" in page.inner_text("#content")
    assert all(r["wepp_260430"] == "" for r in download(page))
    page.select_option("#wy", "2017")
    for k in ["density", "low", "high", "change", "p", "swe"]:
        page.select_option("#measure", k)
        assert "NaN" not in page.inner_html("#content")
    series = download(page)
    jan = next(r for r in series if r["date"] == "2017-01-08")
    assert (
        float(jan["observed"]) == 403.86
        and float(jan["wepp_260430"]) == 441.45
        and round(float(jan["distributed"]), 2) == 450.50
    )
    check_storage(page)
    page.click('[data-view="conditions"]')
    page.select_option("#months", "ND")
    page.select_option("#filter", "out_obs20")
    rows = {r["kind"]: r for r in download(page)}
    assert rows["bare"]["days"] == "104" and rows["dry"]["days"] == "682"
    assert float(rows["bare"]["obs_change"]) == 596.90
    assert (
        float(rows["bare"]["F_change"]) == 170.12 and rows["dry"]["F_mismatch"] == "40"
    )
    page.select_option("#filter", "V")
    page.select_option("#lag", "1")
    assert "NaN" not in page.inner_html("#content")
    page.click('[data-view="events"]')
    assert "64.89" in page.inner_text("#content")
    page.locator("#q").press("ArrowLeft")
    for name in ["q", "snow"]:
        assert "Jan 7, 2017" in page.inner_text("#" + name + "Read")
    page.locator("#snow rect").click(force=True)
    assert "Jan 8, 2017" in page.inner_text("#qRead")
    storm = download(page, "#stormCSV")
    assert len(storm) == 15 and storm[7]["station_SWE_mm"] == jan["observed"]
    assert float(storm[7]["wepp_260430_SWE_mm"]) == 441.45
    for event in page.locator("#storm option").evaluate_all("a=>a.map(o=>o.value)"):
        page.select_option("#storm", event)
        for phase in ["wet", "next2", "next7"]:
            page.select_option("#phase", phase)
            page.locator("#q").press("End")
            assert "NaN" not in page.inner_html("#content")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.select_option("#storm", "2018-04-07/2")
    page.select_option("#phase", "wet")
    hills = download(page, "#hillsCSV")
    assert len(hills) == 12
    assert [
        round(float(r["delivery"]), 2)
        for r in hills
        if r["mode"] == "F" and r["hill"] in ("14", "16")
    ] == [49.26, 7.55]
    assert round(float(download(page)[2]["outlet"]), 2) == 16.00
    assert [
        round(float(r["delivery"]), 2)
        for r in hills
        if r["mode"] == "D" and r["hill"] in ("14", "16")
    ] == [31.02, 4.48]
    assert round(float(download(page)[0]["gauge"]), 2) == 81.56
    assert not errors, errors
    page.close()


def main(site, chrome):
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=site.parent
    )
    with (
        http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server,
        sync_playwright() as api,
    ):
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = api.chromium.launch(executable_path=chrome)
        for width in [1350, 390]:
            for offline in [True, False]:
                for report in ["basin/phase.html", "blackwood.html"]:
                    url = (
                        (HERE / report).as_uri()
                        if offline
                        else f"http://127.0.0.1:{server.server_port}/wepp-forest-rs/work-packages/{HERE.name}/{report}"
                    )
                    page = browser.new_page(
                        viewport={"width": width, "height": 930}, offline=offline
                    )
                    check(page, url, offline, report == "basin/phase.html")
                    print("Passed", width, url, flush=True)
        browser.close()
        server.shutdown()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
