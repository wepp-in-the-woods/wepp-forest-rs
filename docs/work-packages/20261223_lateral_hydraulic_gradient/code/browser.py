from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    b = p.chromium.launch(
        headless=True,
        executable_path=str(
            next(
                Path.home().glob(
                    ".cache/ms-playwright/chromium_headless_shell-1217/*/chrome-headless-shell"
                )
            )
        ),
    )
    t = b.new_page(viewport={"width": 1340, "height": 1130}, offline=True)
    failures = []
    t.on("pageerror", lambda exc: failures.append(str(exc)))
    t.on(
        "request",
        lambda req: (
            None if req.url.startswith(("file:", "blob:")) else failures.append(req.url)
        ),
    )
    t.set_default_timeout(6000)
    t.goto(Path("compare.html").resolve().as_uri())

    def wait():
        expect(t.locator("#status")).to_have_text("")
        assert t.locator("#layersA tbody tr").count() == 6
        assert t.locator("#layersB tbody tr").count() == 6
        assert t.locator("#fork tbody tr").count() == 9
        assert t.locator("#perch tbody tr").count() == 12
        assert t.locator("#drain tbody tr").count() == 10
        assert t.locator("#refine tbody tr").count() == 15

    wait()
    t.screenshot(path="raw/view.png")
    for mode in "DS":
        t.select_option("#mode", mode)
        for rule in [
            "internal",
            "forward",
            "chain",
            "surface",
            "head10",
            "head33",
            "sec33",
            "hourcap",
        ]:
            t.select_option("#rule", rule)
            wait()
            for sub in t.locator("#steps option").all_text_contents():
                t.select_option("#steps", sub)
                for s in [50, 100, 150]:
                    t.click(f'[data-s="{s}"]')
                    wait()
                    assert t.evaluate(
                        "panels.every(p=>p.data.length===480&&Math.abs(p.data[479].total-1000*p.r.lateral)<0.001&&Math.abs(p.data[479].returned-1000*p.r.return)<0.001)"
                    )
                    if rule == "hourcap" and sub == "1":
                        for button, j in [("jumpA", 0), ("jumpB", 1)]:
                            t.click("#" + button)
                            assert int(t.input_value("#hour")) == t.evaluate(
                                "panels[" + str(j) + "].r.onset"
                            )
        for h in ["417 / 1", "417 / 2", "90 / 1", "572 / 1"]:
            t.select_option("#hill", h)
            for year in [1997, 2016, 2005]:
                t.select_option("#year", str(year))
                t.select_option("#bh", "24")
                t.select_option("#bh", "14")
                assert t.locator("#bwtable tbody tr").count() == (
                    6 if h.startswith("572") else 4
                )
    t.select_option("#steps", "1")
    wait()
    t.click('[data-code="control"][data-split="100"]')
    wait()
    assert t.input_value("#hour") == "80"
    for field in ["lat", "total", "returned", "stock", "d2", "sat2"]:
        t.select_option("#field", field)
        t.click("#stop")
        t.press("#plot", "ArrowRight")
        assert t.input_value("#hour") == "361"
    with t.expect_download() as download:
        t.click("#download")
    assert len(download.value.path().read_text().splitlines()) == 5761
    t.set_viewport_size({"width": 390, "height": 820})
    assert t.evaluate("document.documentElement.scrollWidth<=390")
    assert not failures, failures
    print(
        "Offline",
        b.version,
        "both modes, all 144 paired combinations, three dates, all OFEs, 6 plots, desktop/mobile, keyboard, CSV download. No page errors or external requests.",
    )
    b.close()
