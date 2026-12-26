"""Exercise the offline artifact and optional work-package site URL in Chromium."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    p = browser.new_page(viewport={"width": width, "height": 930}, offline=offline)
    issues = []
    p.on("pageerror", lambda e: issues.append(str(e)))
    p.on("requestfailed", lambda r: issues.append(r.url))
    p.set_default_timeout(9000)
    p.goto(url)
    f = p.locator

    def ready():
        for button in ["dailyCsv", "hourCsv"]:
            p.wait_for_selector("#" + button + ":enabled")
        assert p.evaluate(
            """innerWidth>=document.body.scrollWidth &&
            [...document.querySelectorAll('.chart svg')].every(s=>!s.innerHTML.includes('NaN'))"""
        )

    def download(which):
        with p.expect_download() as task:
            f(which).click()
        with task.value.path().open() as stream:
            return list(csv.DictReader(stream))

    ready()
    assert f("#day").inner_text() == "2022-04-01"
    assert (
        "444.5 mm" in f("#values").inner_text()
        and "437.1 mm" in f("#values").inner_text()
    )
    f("#daySlider").press("ArrowRight")
    assert f("#day").inner_text() == "2022-04-02"
    f("#season").hover(position={"x": 15, "y": 90})
    assert f("#day").inner_text() == "2021-10-01"
    f("#show2").press("Space")
    assert "Whole pack" not in f("#values").inner_text()
    f("#show2").press("Space")
    for field in range(1, 6):
        f("#measure").select_option(str(field))
        ready()
    f("#station").select_option("724")
    ready()
    f("#year").select_option("1984")
    ready()
    data = download("#dailyCsv")
    assert len(data) == 366 and data[-1]["date"] == "1984-09-30"
    assert data[151]["date"] == "1984-02-29" and not data[151]["gate_depth_m"]
    assert (
        f("#date").input_value() == "2022-01-24"
        and "5.86 mm" in f("#totals").inner_text()
    )
    f("#hourSlider").press("End")
    assert f("#hour").inner_text() == "24:00"
    f("#max").click()
    assert p.evaluate("hourIndex===maxHour()")
    data = download("#hourCsv")
    assert len(data) == 24 and data[-1]["hour_end"] == "24"
    assert abs(sum(float(r["drain_release_mm"]) for r in data) - 5.8604) < 0.0001
    assert all(float(r["contact_release_mm"]) == 0 for r in data)
    f("#toDay").click()
    ready()
    assert (
        f("#day").inner_text() == "2022-01-24" and f("#station").input_value() == "848"
    )
    f("#toHour").click()
    ready()
    assert (
        f("#sample").input_value() == "all" and f("#date").input_value() == "2022-01-24"
    )
    for button, date in [
        ("sun", "2012-02-05"),
        ("storm", "2017-01-08"),
        ("example", "2022-01-24"),
    ]:
        f("#" + button).press("Enter")
        ready()
        assert f("#date").input_value() == date
    f("#point").select_option("724")
    f("#sample").select_option("cold")
    ready()
    assert f("#date option").count() == 2
    f("#score").select_option("spells")
    assert "12.58" in f("#scores").inner_text()
    f("#case").select_option("rst-daily")
    assert "123.64" in f("#armTable").inner_text()
    if not offline:
        for link in [
            "../package.md.html",
            "README.md.html",
            "../enthalpy/enthalpy.html",
        ]:
            assert p.request.get(
                f('a[href="' + link + '"]').first.evaluate("a=>a.href")
            ).ok
    elif width > 1000:
        assert p.evaluate("""async()=>{
            let n=0,clear=0;
            for(const d of Object.values(days))for(const v of Object.values(d)){
                const a=await decode(v);
                if(!a.every(r=>r.length===28 && [4,10,16,22].every(i=>r[i]>=0)))return false;
                n+=a.length;
            }
            for(const d of Object.values(hours))for(const [sample,freeze,v] of Object.values(d)){
                const a=await decode(v);
                if(a.length!==24|| !a.every(r=>r.length===15 && Math.abs(r[6]-r[7]-r[8])<2e-6))return false;
                if(sample==="cold")clear++;
            }
            return n===62824 && clear===155
        }""")
    assert not issues, issues
    print(width, url, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path in [
            Path(__file__).resolve().with_name("conduction.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(b, path, width)
        b.close()
