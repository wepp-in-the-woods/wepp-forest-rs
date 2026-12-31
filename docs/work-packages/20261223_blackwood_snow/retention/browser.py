"""Offline and optional Pages checks with Chromium and Playwright."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    p = browser.new_page(viewport={"width": width, "height": 950}, offline=offline)
    p.set_default_timeout(5000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("requestfailed", lambda req: errors.append(req.url))
    p.goto(url)
    find = p.locator
    assert "109.94 mm" in find("#numbers").inner_text()
    assert "195.58 mm" in find("#numbers").inner_text()
    assert "5,591" in find("#summary").inner_text()
    find("#plot").hover(position={"x": 48, "y": 40})
    assert "2022-04-22" in find("#numbers").inner_text()
    find("#day").press("ArrowRight")
    assert "2022-04-23" in find("#numbers").inner_text()
    find("#day").press("End")
    for tag, loss in [
        ("swe", "0.00"),
        ("age", "0.00"),
        ("density", "108.53"),
        ("limit", "127.68"),
    ]:
        find("#trial").select_option(tag)
        assert find("#table tr").last.locator("td").nth(4).inner_text() == loss
    find("#period").select_option("5")
    assert "28.81" in find("#summary").inner_text()
    find('[data-trial="density"]').press("Enter")
    assert find("#trial").input_value() == "density"
    find("#air").select_option("embedded")
    assert "103.63" in find("#table").inner_text()
    assert "4.47" in find("#wet").inner_text()
    for metric in ["s", "depth", "rho"]:
        find("#metric").select_option(metric)
        assert "NaN" not in find("#plot").inner_html()
    count = 0
    for site in ["784", "809", "724", "848"]:
        find("#site").select_option(site)
        count += find("#spell option").count()
        find("#spell").select_option(index=0)
        assert "NaN" not in find("#plot").inner_html()
    assert count == 1565
    find("#ward").click()
    with p.expect_download() as download:
        find("#save").click()
    with download.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
        assert len(rows) == 33 and rows[-1]["date"] == "2022-05-02"
        assert rows[-1]["cumulative_loss_mm"] == "0.00"
    assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    if not offline:
        assert find("a.brand").get_attribute("href") == "../package.md.html"
        for href in ["README.md.html", "../package.md.html", "../air/stations.html"]:
            link = find(f'a[href="{href}"]').first
            assert p.request.get(link.evaluate("a=>a.href")).ok
    assert not errors, errors
    print(url, width, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as tools:
        chromium = tools.chromium.launch()
        for link in [
            Path(__file__).resolve().with_name("retention.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(chromium, link, width)
        chromium.close()
