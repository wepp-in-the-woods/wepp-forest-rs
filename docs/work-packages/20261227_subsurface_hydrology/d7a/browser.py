"""Manual offline and project-path checks for the embedded report."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, file, url, scratch, w):
    p = browser.new_page(viewport={"width": w, "height": 910})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(30000)
    if url == file.as_uri():
        p.context.set_offline(True)
    res = p.goto(url + "#response")
    assert url.startswith("file:") or res.ok
    p.wait_for_function(
        "document.querySelector('#loading').hidden || document.querySelector('#loading').innerText.includes('Unable')"
    )
    assert not errors, errors
    loc = p.locator
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert 0 <= loc("#response").bounding_box()["y"] < 100
    assert loc(".plot svg").count() == 14, loc(".plot svg").count()
    assert "291.1" in loc("#gridTable").inner_text()
    assert (
        "1997-01-01" in loc("#hydro .reading").inner_text()
        or "1997" in loc("#hydro .reading").inner_text()
    )
    p.screenshot(path=str(scratch / f"d7a-{w}.png"))
    assert loc("#d6Grid tbody tr").count() == 4
    assert loc("#d6Grid tr.win td").first.inner_text() == "D10"
    assert loc("#prismPair tbody tr").count() == 4
    with (file.parent / "scores.csv").open() as f:
        scores = {(r["model"], r["period"], r["step"]): r for r in csv.DictReader(f)}
    for selector, period in [("#d6Grid", "1980–2025"), ("#prismPair", "1981–2025")]:
        for tr in loc(selector + " tbody tr").all():
            cells = tr.locator("td").all_text_contents()
            key = cells[0]
            grid = selector == "#d6Grid"
            step = "daily" if grid else cells[4]
            row = scores[key, period, step]
            start = 3 if grid else 6
            if grid:
                assert cells[1:3] == [key[1:3], "0.80" if key.endswith("L") else "0.95"]
                monthly = scores[key, period, "monthly"]
                assert cells[-2:] == [
                    f"{float(monthly[k]):.4f}" for k in ("nse", "kge")
                ]
            else:
                assert cells[2:4] == ["25", "0.95"]
                assert key in {"Q25", "D25"} and int(cells[5].replace(",", "")) == int(
                    row["n"]
                )
            assert cells[start : start + 5] == [
                format(float(row[k]), fmt)
                for k, fmt in zip(
                    ("joint", "nse", "kge", "bias_pct", "rmse"),
                    (".4f", ".4f", ".4f", "+.2f", ".3f"),
                    strict=True,
                )
            ]
    for button, first in [("openGrid", "D10"), ("openWeather", "Q25")]:
        loc("#" + button).press("Enter")
        assert (
            loc("#left").input_value() == first and loc("#right").input_value() == "D25"
        )
        assert loc("#left").evaluate("el=>el===document.activeElement")
    loc("#hydro svg").press("Home")
    assert "1996-12-23" in loc("#hydro .reading").inner_text()
    loc("#hydro svg").press("ArrowRight")
    assert "1996-12-24" in loc("#hydro .reading").inner_text()
    loc("#hydro svg").hover()
    assert "1996-12-24" not in loc("#hydro .reading").inner_text()
    loc("#year").select_option("2022")
    loc("#month").select_option("04")
    assert "2022-04-" in loc("#hydro .reading").inner_text()
    loc("#step").select_option("monthly")
    assert (
        "552" in loc("#fitTable").inner_text()
        and "PRISM" not in loc("#fitTable").inner_text()
    )
    loc("#period").select_option("1981–2025")
    loc("#step").select_option("monthly")
    assert (
        "540" in loc("#fitTable").inner_text()
        and "PRISM" in loc("#fitTable").inner_text()
    )
    assert "705.2" in loc("#weatherBudget").inner_text()
    loc("#weatherPeriod").select_option("Apr–Jul")
    assert "402.4" in loc("#weatherBudget").inner_text()
    assert "0.753" in loc("#weatherOffset").text_content()
    assert "21.49" in loc("#rates").inner_text()
    assert "0.394" in loc("#transients").inner_text()
    assert loc("#excluded tbody tr").count() == 6
    assert "0.6951" in loc("#excluded tbody tr").nth(1).inner_text()
    loc("#sensitivity svg").press("Home")
    assert "0.7148" in loc("#sensitivity .reading").inner_text()
    loc("#sensitivity svg").press("ArrowRight")
    assert "1997-01-01" in loc("#sensitivity .reading").inner_text()
    loc("#responseMetric").select_option("kge")
    loc("#sensitivity svg").press("End")
    assert "0.8202" in loc("#sensitivity .reading").inner_text()
    assert "0.8202" in loc("#excluded tbody tr").nth(3).inner_text()
    loc("#response").screenshot(path=str(scratch / f"storms-{w}.png"))
    loc("#peakPairs button").nth(1).press("Enter")
    assert loc("#block").input_value() == "2005-12-31"
    assert loc("#block").evaluate("el=>el===document.activeElement")
    assert loc("#left").input_value() == "D25" and loc("#right").input_value() == "Q25"
    assert "132.89" in loc("#halfStats").inner_text()
    for key in ("intensity", "response", "leverage"):
        with p.expect_download() as item:
            loc(f'[data-csv="{key}"]').click()
        with (
            item.value.path().open() as download,
            (file.parent / "prism" / f"{key}.csv").open() as source,
        ):
            rows = list(csv.DictReader(download))
            for src, row in zip(csv.DictReader(source), rows, strict=True):
                for field, value in src.items():
                    if value != row[field]:
                        assert abs(float(value) - float(row[field])) < 1e-9
    loc("#best").click()
    loc("#forcing").click()
    assert loc("#left").input_value() == "Q25"
    loc("#snowMetric").select_option("depth_m")
    loc("#group").select_option("above_or_at_2300")
    loc("#survey").select_option("2017-1")
    assert loc("#snowMetric").input_value() == "swe_mm"
    assert (
        "2017-01-06" in loc("#gridTable").inner_text()
        and loc("#gridTable tbody tr").count() == 5
    )
    loc("#survey").select_option("2018-2")
    assert "2018-04-04" in loc("#gridTable").inner_text()
    loc("#site").select_option("784-210")
    loc("#snowLine svg").press("Home")
    assert "2021-10-01" in loc("#snowLine .reading").inner_text()
    loc("#hill").select_option("101")
    assert loc("#layerTable tbody tr").count() > 0
    loc("#reviewPair").select_option("PRISM")
    loc("#flags").select_option("All tests")
    assert loc("#reviewTable tbody tr").count() == 244
    with p.expect_download() as item:
        loc('[data-csv="daily"]').click()
    with item.value.path().open() as f:
        daily = list(csv.DictReader(f))
    assert len(daily) == 16802 and daily[365]["Q25"] == "" and daily[366]["Q25"] != ""
    if url.startswith("http"):
        for link in p.locator("a[href]").evaluate_all("els=>els.map(x=>x.href)"):
            if link.startswith("http://127.0.0.1"):
                assert p.request.get(link).ok, link
    assert not errors, errors
    print(w, url, loc("#answer").inner_text(), flush=True)
    p.close()


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    file = Path(sys.argv[2]).resolve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for url in [file.as_uri(), *sys.argv[3:]]:
            for width in [1360, 390]:
                check(browser, file, url, folder, width)
        browser.close()
