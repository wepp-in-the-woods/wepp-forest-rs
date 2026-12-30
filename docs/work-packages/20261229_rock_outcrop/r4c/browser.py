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
    assert loc("#selected").inner_text() == "1980"
    loc("#chart").click()
    assert 1980 < int(loc("#selected").inner_text()) < 2003
    loc("#metric").select_option("opens")
    assert "20,736" in loc("#cost").inner_text()
    assert "1,728" in loc("#cost").inner_text()
    loc("summary").press("Enter")
    loc("#mib").select_option("1024")
    assert "rejected" in loc("#plan").inner_text()
    assert "6 + 5 + 5 + 4 + 4" in loc("#plan").inner_text()
    assert "Later decoding" in loc("#phases").inner_text()
    assert "34.11" in loc("#clean").inner_text()
    loc("#arm").select_option("A")
    assert "216.83" in loc("#clean").inner_text()
    assert "536.7" in loc("#caption").inner_text()
    assert "rejected" not in loc("#plan").inner_text()
    assert "37.50" in loc("#carry").inner_text()
    assert "A from" in loc("#chart svg").get_attribute("aria-label")
    for name in ["clean_days", "annual", "routes", "admission", "carryover"]:
        loc("#dataset").select_option(name)
        with page.expect_download() as dl:
            loc("#download").press("Enter")
        assert (
            dl.value.path().read_bytes()
            == Path(__file__).with_name("results").joinpath(name + ".csv").read_bytes()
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
