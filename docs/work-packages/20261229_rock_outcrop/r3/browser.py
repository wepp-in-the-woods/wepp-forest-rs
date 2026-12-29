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
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert loc("#hill option").count() == 102 and loc("#period option").count() == 25
    assert loc("#flood tbody tr").count() == 7
    assert (
        loc("#positive tbody tr").count() == 6 and loc("#coverplots .row").count() == 26
    )
    assert "Hill 793" in loc("#site").inner_text()
    assert "NaN" not in loc("main").inner_text()
    assert "0.000" in loc("#factor").inner_text()
    loc("#rr").press("Home")
    assert "1.000" in loc("#factor").inner_text()
    loc("#to143").press("Enter")
    assert "OFE 5" in loc("#detail").inner_text()
    assert "shrub" in loc("#detail").inner_text()
    assert "energy was 0.00 " not in loc("#detail").inner_text()
    loc("#arm").select_option("D1")
    loc("[data-date='1994-10-27']").press("Enter")
    assert "1994-10-24" in loc("#flood").inner_text()
    loc("#rank").press("ArrowRight")
    assert "Rank 2 " in loc("#day").inner_text()
    loc("#duration svg").click()
    assert "Rank 48 " in loc("#day").inner_text()
    loc("[data-h='149']").press("Enter")
    loc("#profile button").first.press("Enter")
    assert "OFE 1" in loc("#detail").inner_text()
    assert "D1" in loc("#site").inner_text()
    loc("#period").select_option("1999-11-25")
    assert "1999-11-22" in loc("#flood").inner_text()
    for group in [
        "terminal",
        "interior",
        "majority",
        "plurality",
        "diagnostic",
        "control",
    ]:
        loc("#group").select_option(group)
        assert "NaN" not in loc("#balance").inner_text()
    assert "33 hills" in loc("#label").inner_text()
    loc("#hill").select_option("1")
    assert "D0" in loc("#site").inner_text()
    loc("#group").select_option("candidate")
    loc("#period").select_option("autumn")
    with page.expect_download() as item:
        loc("#download").click()
    assert "candidate,D1,autumn,68" in item.value.path().read_text()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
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
