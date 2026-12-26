"""Manual browser verification against the independently aggregated counts."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
LOCAL = (HERE / "phase.html").as_uri()


def check(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    if url == LOCAL:
        page.context.set_offline(True)
    response = page.goto(url)
    assert url == LOCAL or response.ok
    loc = page.locator
    assert "291 more snow hits" in loc("#finding").inner_text()
    assert "991 of 2,173" in loc("#warm").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if width > 900:
        with (HERE / "counts.csv").open() as f:
            checks = list(csv.DictReader(f))
        result = page.evaluate(
            """tests => tests.map(row => {
            $('sample').value=row.sample;
            $('station').value=row.station;
            $('forcing').value=row.weather;
            $('threshold').value=row.rule==='HP'?'-1.5':row.rule.slice(3);
            draw();
            const key=row.rule==='HP'?'hp':'rst';
            return Array.from(document.querySelectorAll('[data-key="'+key+'"] b'),
                              e=>e.textContent.replaceAll(',',''));
        })""",
            checks,
        )
        for row, cells in zip(checks, result, strict=True):
            assert cells == [row[k] for k in ("tp", "fn", "fp", "tn")], row
        loc("#reset").click()
    miss = loc('button[data-key="rst"][data-cell="1"]')
    miss.press("Enter")
    assert "396 records" in loc("#detailTitle").inner_text()
    assert loc("#detail tbody tr").count() == 60
    loc("#hide").press("Enter")
    assert miss.evaluate("el=>document.activeElement===el")
    loc("#metric").select_option("falseRate")
    loc('[data-site="MFR"]').click()
    assert "20 observed snow" in loc("#sampleSize").inner_text()
    loc("#near").click()
    assert "221 cleared, 16 remained and 8 new" in loc("#paired").inner_text()
    loc(".bin").nth(3).focus()
    assert "Observed 759" in loc("#binInfo").inner_text()
    loc("#threshold").select_option("-2")
    loc("#forcing").select_option("measured")
    assert loc('[data-key="hp"][data-cell="0"] b').inner_text() == "1,776"
    with page.expect_download() as out:
        loc("#csv").click()
    with out.value.path().open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 3969
    assert sum(r["rst"] == "Snow" for r in rows) == 263
    with page.expect_download() as out:
        loc("#raw").click()
    assert out.value.path().read_bytes() == (HERE / "wet.csv").read_bytes()
    assert not errors, errors
    print("OK", width, url)
    page.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for url in [LOCAL, *sys.argv[1:]]:
        for width in [1280, 390]:
            check(browser, url, width)
    browser.close()
