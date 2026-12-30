"""Exercise local downloads, keyboard controls and the hosted report."""

import csv
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def download(page, button):
    with page.expect_download() as event:
        page.locator(button).click()
    with event.value.path().open() as handle:
        return list(csv.DictReader(handle))


def check(browser, url, width):
    errors = []
    page = browser.new_page(
        viewport={"width": width, "height": 900}, offline=url.startswith("file:")
    )
    page.set_default_timeout(8000)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(url)
    loc = page.locator
    assert not errors, errors
    assert loc("#date option").count() == 23
    assert "42.76" in loc("#cursor").inner_text()
    for k in ["storage", "recharge_mm_d", "flow"]:
        loc("#season").select_option(k)
        loc("#month").press("End")
        assert "Sep" in loc("#seasonTitle").inner_text()
        loc("#cycle svg").click()
    monthly = download(page, "#months")
    assert len(monthly) == 12 and sum(int(r["n"]) for r in monthly) == 7942
    week = download(page, "#saveWeek")
    assert (
        len(week) == 7
        and week[3]["date"] == "1999-11-25"
        and round(float(week[3]["obs"]), 2) == 42.76
    )
    assert "H_t" not in week[0] and "H" in week[0]
    loc("#day").press("Home")
    assert "1999-11-22" in loc("#cursor").inner_text()
    for k in ["hydro", "storm"]:
        loc(f"#{k} svg").click()
        assert "1999-11-25" in loc("#cursor").inner_text()
        loc("#day").press("End")
        assert "1999-11-28" in loc("#cursor").inner_text()
    for sample, n in [
        ("all", 100),
        ("other", 77),
        ("autumn_no_flags", 22),
        ("autumn", 23),
    ]:
        loc("#sample").select_option(sample)
        assert loc("#date option").count() == n
        loc("#date").press("End")
        assert loc("#date").input_value() in loc("#cursor").inner_text()
    for kg, expected in [("1000", ["7", "7"]), ("100", ["44", "49"])]:
        loc("#cut").select_option(kg)
        assert loc("#counts tbody tr td:nth-child(3)").all_inner_texts()[1:] == expected
    for model, n in [("F", 36), ("E", 301), ("C", 305)]:
        loc("#arm").select_option(model)
        assert loc("#event option").count() == n
        for order in ["date", "before_t", "share", "two_year_t", "outlet_t"]:
            loc("#order").select_option(order)
            loc("#event").press("End")
            assert f"of {n}." in loc("#eventRead").inner_text()
            assert not any(
                s in loc("main").inner_text()
                for s in ("Infinity", "undefined", "NaN", "@@")
            )
        loc("#event").select_option("1")
        loc("#rank svg").click()
        assert loc("#event").input_value() != "1"
        loc("#whichYears").select_option("all")
        loc("#whichYears").select_option("stored")
        loc("#year").press("Home")
        assert "1982" in loc("#ageTitle").inner_text()
        loc("#annual svg").click()
        assert "1982" not in loc("#ageTitle").inner_text()
        rows = download(page, "#saveEvent")
        assert len(rows) == n and rows[0]["model"] == model
        assert all(
            0 <= float(r["before_t"]) <= float(r["via_bed_t"]) <= float(r["outlet_t"])
            for r in rows
        )
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if url.startswith("http"):
        for anchor in loc("a").all():
            href = anchor.evaluate("a=>a.href")
            if urlsplit(href).netloc == urlsplit(url).netloc and "#" not in href:
                assert page.request.get(href).ok, href
    assert not errors, errors
    print(url, width, "ok")
    page.close()


if __name__ == "__main__":
    with (
        sync_playwright() as pw,
        pw.chromium.launch(executable_path=sys.argv[1]) as browser,
    ):
        for target in sys.argv[2:]:
            for width in [1280, 390]:
                check(
                    browser,
                    target
                    if target.startswith("http")
                    else Path(target).resolve().as_uri(),
                    width,
                )
