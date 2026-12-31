"""Check the published report and its offline copy at two viewport sizes."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    errors = []
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 900}, offline=offline)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.set_default_timeout(6000)
    loc = page.locator
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert "97.5%" in loc("#summary").inner_text()
    assert "140,842" in loc("#yearTable").inner_text()
    loc("#year").press("End")
    assert loc("#selected").inner_text() == "2003"
    loc("#year").press("Home")
    assert "1980" in loc("#caption").inner_text()
    loc("#measure").select_option("events")
    assert "Surface events" in loc("#chart svg").get_attribute("aria-label")
    loc("#chart").click()
    assert 1980 < int(loc("#selected").inner_text()) < 2003
    assert "917,739" in loc("#transfers").inner_text()
    loc("#wet").press("Enter")
    assert loc("#hill").input_value() == "790"
    loc("#outlet").select_option("zero")
    assert "5,588" in loc("#transfers").inner_text()
    loc("#hill").select_option("16")
    assert "0 hill-days" in loc("#selection").inner_text()
    loc("#hill").select_option("10")
    assert "20,736" in loc("#sample").inner_text()
    loc("#ofes").select_option("4")
    assert "323.47" in loc("#sizes").inner_text()
    loc("summary").first.press("Enter")
    assert loc("#baseline").is_visible()
    loc("summary").last.press("Enter")
    assert "HBP parser" in loc("#samples").inner_text()
    with page.expect_download() as dl:
        loc("#download").press("Enter")
    assert (
        dl.value.path().read_bytes()
        == Path(__file__).with_name("results").joinpath("annual.csv").read_bytes()
    )
    if not offline:
        for anchor in loc("header nav a").all():
            assert page.request.get(anchor.evaluate("a => a.href")).ok
    assert not errors, errors
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    print(width, url, "ok")
    page.close()


if __name__ == "__main__":
    with (
        sync_playwright() as pw,
        pw.chromium.launch(executable_path=sys.argv[1]) as browser,
    ):
        for arg in sys.argv[2:]:
            for width in (1300, 390):
                check(
                    browser,
                    arg if arg.startswith("http") else Path(arg).resolve().as_uri(),
                    width,
                )
