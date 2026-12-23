"""Manual browser checks. Pass the Pages build path to include the site copy."""

import csv
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def download(page):
    with page.expect_download() as pending:
        page.click("#export")
    with pending.value.path().open() as f:
        return list(csv.DictReader(f))


def check(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "console", lambda msg: print(msg.text[:160]) if msg.type == "error" else None
    )
    page.goto(url)
    page.wait_for_selector("#RST", timeout=8000)
    assert "0.531734" in page.inner_text("#RSTRead")
    assert "3.25717" in page.inner_text("#HPRead")
    page.locator("#HP").press("End")
    assert "+4 °C" in page.inner_text("#HPRead")
    page.locator("#HP").press("ArrowLeft")
    assert "+4 °C" not in page.inner_text("#HPRead")
    page.select_option("#window", "0.01")
    page.select_option("#focus", "809")
    page.select_option("#metric", "kge")
    if width > 1000:
        rows = download(page)
        with (HERE / "response.csv").open() as f:
            for a, b in zip(rows, csv.DictReader(f), strict=True):
                assert (
                    a["rule"] == b["rule"]
                    and abs(float(a["joint"]) - float(b["joint"])) < 1e-12
                )
    page.locator('nav [data-view="locations"]').press("Enter")
    assert page.locator(".mapFrame").count() == 2
    assert page.locator("[data-station]").count() == 5
    assert (
        page.locator(".mapFrame image")
        .first.get_attribute("href")
        .startswith("data:image/jpeg")
    )
    assert page.locator("[data-station]").evaluate_all(
        """pins=>pins.every(pin=>{
          const map=pin.closest(".mapFrame").getBoundingClientRect();
          const box=pin.getBoundingClientRect();
          return box.left>=map.left && box.right<=map.right;
        })"""
    )
    for station, reason in {
        428: "no calibration weight",
        724: "half is shrub",
        784: "within 1 m",
        809: "same two hills",
        848: "different sun exposure",
    }.items():
        pin = page.locator(f'[data-station="{station}"]')
        pin.press("Enter")
        assert pin.get_attribute("aria-pressed") == "true"
        assert page.input_value("#pair").startswith(str(station) + "-")
        assert reason in page.inner_text("#pairReason")
    assert "111°" in page.inner_text("#pairReason")
    page.locator('[data-pair="809-149"]').click()
    assert "188°" in page.inner_text("#pairReason")
    assert "7.37 km" in page.inner_text(".locator")
    locations = download(page)
    assert len(locations) == 7 and {r["site"] for r in locations} == {
        "428",
        "724",
        "784",
        "809",
        "848",
    }
    ward = next(r for r in locations if r["site"] == "848" and r["hill"] == "195")
    assert (
        float(ward["latitude"]) == 39.13545 and float(ward["longitude"]) == -120.21865
    )
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.locator(".mapLink").click()
    assert page.input_value("#pair") == "809-149" and page.locator("#snow").is_visible()
    page.locator('#content [data-view="locations"]').click()
    assert page.locator('[data-station="809"]').get_attribute("aria-pressed") == "true"
    page.select_option("#pair", "848-195")
    for view in ["profile", "site", "robust", "checks"]:
        page.locator(f'nav [data-view="{view}"]').press("Enter")
        if view == "site":
            page.locator("#snow").press("ArrowRight")
            assert "2022-04-10" in page.inner_text("#snowRead")
            page.select_option("#mode", "S")
            page.select_option("#field", "depth")
            page.select_option("#pair", "428-195")
            rows = download(page)
            assert len(rows) == 365 and rows[0]["wepp_260430"] == ""
            assert all(row["mode"] == "S" for row in rows)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), view
        assert not any(s in page.inner_text("#content") for s in ["NaN", "undefined"])
    if url.startswith("http"):
        for a in page.locator("#links a,.study-trail a").all():
            href = a.evaluate("a=>a.href")
            if href.startswith("https://github.com/"):
                # This history link references a local, unpublished commit.
                assert href.endswith("/20261223_blackwood_snow/calibration/fit.html")
            else:
                assert "/wepp-forest-rs/" in href and page.request.get(href).ok, href
    page.goto(url + "#locations")
    page.reload()
    page.wait_for_selector(".mapFrame")
    assert not errors, errors
    print("Passed", width, url, flush=True)
    page.close()


if __name__ == "__main__":
    urls = [(HERE / "fit.html").as_uri()]
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).resolve()
        handler = functools.partial(
            http.server.SimpleHTTPRequestHandler, directory=target.parent
        )
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        urls.append(
            f"http://127.0.0.1:{server.server_port}/{target.name}/work-packages/{HERE.parent.name}/calibration/fit.html"
        )
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for url in urls:
            for width in [1350, 390]:
                check(browser, url, width)
        browser.close()
