"""Manual site and offline checks with a supplied Chromium executable."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    errors = []
    page = browser.new_page(
        viewport={"width": width, "height": 900}, offline=url.startswith("file:")
    )
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(8000)
    page.goto(url)
    loc = page.locator
    try:
        loc("#metrics strong").first.wait_for()
    except Exception:
        print(errors, loc("#loading").inner_text())
        raise
    assert not errors, errors
    assert "25.1%" in loc("#metrics").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert loc("#hill option").count() == 102 and loc("#storm option").count() == 23
    assert "333.83" in loc("#fates").inner_text()
    loc("#stop").select_option("14")
    assert "339.34" in loc("#fates").inner_text()
    loc("#week").select_option("1994-10-27")
    assert "116.54" in loc("#fates").inner_text()
    loc("#arm").select_option("C")
    assert "No mineral" in loc("#cells").inner_text()
    loc("#profile button").last.press("Enter")
    assert loc("#cells tr").count() > 3
    loc("#span").select_option("week")
    assert "1994-10-31" in loc("#stamp").inner_text()
    loc("#span").select_option("hour")
    loc("#track g").nth(4).click()
    loc("#clock").press("ArrowRight")
    assert loc("#clock").input_value() == "5"
    for h in [790, 396, 149, 793]:
        loc("#focus").select_option(str(h))
        for a in ["M", "B", "C", "D0", "D1"]:
            loc("#arm").select_option(a)
            assert "NaN" not in loc("#report").inner_text()
    loc("#week").select_option("1999-11-25")
    loc("#contrasts g").last.press("Enter")
    assert loc("#period").input_value() == page.evaluate("D.windows.at(-1).date")
    loc("#sample").select_option("control")
    loc("#period").select_option("annual")
    assert "33 hills" in loc("#groupNote").inner_text()
    loc("#hill").select_option("1")
    loc("#storm").select_option(index=0)
    assert "table" in loc("#hplot").inner_text()
    loc("#pair").click()
    loc("#hplot g").first.focus()
    assert "1999-11-22" in loc("#dayread").inner_text()
    for button in ["download", "summaryCSV"]:
        with page.expect_download() as item:
            loc("#" + button).click()
        assert "D1" in item.value.path().read_text() or button == "download"
    if url.startswith("http"):
        links = page.eval_on_selector_all("main a,header a", "els=>els.map(e=>e.href)")
        for link in set(links):
            if "#" not in link:
                assert page.request.get(link).ok, link
    assert not errors, errors
    print("pass", width, url)
    page.close()


if __name__ == "__main__":
    with (
        sync_playwright() as p,
        p.chromium.launch(executable_path=sys.argv[1]) as browser,
    ):
        for url in sys.argv[2:]:
            for width in (1300, 390):
                check(
                    browser,
                    url if url.startswith("http") else Path(url).resolve().as_uri(),
                    width,
                )
