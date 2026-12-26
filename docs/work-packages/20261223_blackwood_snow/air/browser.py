"""Opt-in smoke test for the standalone report or its Pages URL."""

import csv
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def download(page, button):
    with page.expect_download() as event:
        page.locator(button).click()
    with event.value.path().open() as stream:
        return list(csv.DictReader(stream))


def verify(browser, url, width):
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 920}, offline=offline)
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: errors.append(r.url))
    page.goto(url)
    find = page.locator
    assert "2022-03-13" in find("#readout").inner_text()
    assert "642.62 mm" in find("#readout").inner_text()
    assert find("#all td").count() == 56
    assert find("#map g").count() == 4
    assert "76 / 172" in find("#changes").inner_text()
    find("#plot").hover(position={"x": 50, "y": 50})
    assert "2021-10" in find("#readout").inner_text()
    find("#april").click()
    find("#day").press("ArrowRight")
    assert "2022-04-02" in find("#readout").inner_text()
    find("#peak").click()
    assert "2022-03-13" in find("#readout").inner_text()
    find("#phase").select_option("hp")
    assert "99 / 172" in find("#changes").inner_text()
    find('[data-k="e"]').click()
    assert "581.05 mm" in find("#readout").inner_text()
    find("#score").select_option("fall")
    find('[data-year="1983"]').press("Enter")
    assert find("#back").is_disabled()
    find('[data-k="d"]').click()
    assert "No reading" in find("#readout").inner_text()
    find("#site").select_option("784")
    find("#year").select_option("2025")
    assert find("#next").is_disabled()
    assert "No reading" not in find("#readout").inner_text()
    find('#map [data-site="809"]').press("Space")
    assert find("#site").input_value() == "809"
    find('#all [data-site="848"]').first.click()
    assert find("#site").input_value() == "848"
    find("#year").select_option("2020")
    rows = download(page, "#export")
    assert len(rows) == 366 and rows[151]["date"] == "2020-02-29"
    for day in find("[data-fix]").all_text_contents():
        find(f'[data-fix="{day}"]').click()
        assert day in find("#readout").inner_text()
        assert "Reversed" in find("#notice").inner_text()
    rows = download(page, "#export")
    assert [r["date"] for r in rows if r["gridmet_repaired"] == "1"] == ["2018-11-22"]
    assert len(download(page, "#exportScores")) == 32
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    if not offline:
        for href in ["README.md.html", "../package.md.html"]:
            link = find(f'a[href="{href}"]').first
            assert page.request.get(link.evaluate("a => a.href")).ok
    assert not errors, errors
    page.close()
    print(width, url, "OK")


if __name__ == "__main__":
    with sync_playwright() as tools:
        browser = tools.chromium.launch()
        for address in [Path(__file__).resolve().with_name("stations.html").as_uri(), *sys.argv[1:]]:
            for width in [1360, 390]:
                verify(browser, address, width)
        browser.close()
