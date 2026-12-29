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
    page.set_default_timeout(15000)
    page.goto(url)
    loc = page.locator
    try:
        loc("#loading").wait_for(state="hidden")
    except Exception:
        print(errors, loc("#loading").inner_text())
        raise
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert (
        loc("#event option").count() == 23
        and loc("#event").input_value() == "1999-11-25"
    )
    assert "42.76" in loc("#week").inner_text() and "12.86" in loc("#week").inner_text()
    assert loc("#week tbody tr").count() == 4
    assert loc("#scores tbody tr").count() == 7
    for key in ["hydro", "limbs", "monthly", "fdc", "rank", "lows"]:
        chart = loc("#" + key)
        chart.locator("svg[role=img]").hover()
        slide = chart.locator("input")
        slide.press("Home")
        first = chart.locator(".read").inner_text()
        slide.press("End")
        assert chart.locator(".read").inner_text() != first
    loc("#relative").press("Space")
    assert "Average share" in loc("#limbs").inner_text()
    loc("#group").select_option("all")
    assert loc("#event option").count() == 100
    loc("#native").uncheck()
    assert loc("#week tbody tr").count() == 3
    loc("#arm").select_option("D1")
    loc("#oct").press("Enter")
    assert loc("#event").input_value() == "1994-10-27"
    assert "22.12" in loc("#peak").inner_text()
    loc("#next").press("Enter")
    loc("#prev").press("Enter")
    with page.expect_download() as downloaded:
        loc("#csv").click()
    csv = downloaded.value.path().read_text().splitlines()
    assert len(csv) == 8 and csv[4].startswith("1994-10-27,")
    assert abs(float(csv[4].split(",")[2]) - 22.1154571884) < 1e-8
    loc("summary").last.press("Enter")
    loc('[data-date="1999-11-25"]').press("Enter")
    assert loc("#event").input_value() == "1999-11-25"
    loc("#group").select_option("autumn_no_flags")
    assert loc("#event option").count() < 23
    loc("#year").select_option("1994")
    loc("#quantity").select_option("soil_change")
    loc("#quality").select_option("no_flags")
    loc("#log").press("Space")
    for choice in ["days", "hill", "bed", "total", "episode"]:
        loc("#mass").select_option(choice)
    assert loc("#origins tbody tr").count() == 5
    assert all(
        token not in loc("main").inner_text()
        for token in ["NaN", "undefined", "Infinity", "@@"]
    )
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print(width, url, "ok")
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
