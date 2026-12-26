"""Check charts, controls, packaged records, exports and Pages routes."""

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
    p.set_default_timeout(7000)
    p.goto(url)
    f = p.locator

    def ready():
        p.wait_for_selector("#export:enabled")
        assert p.evaluate(
            "innerWidth>=document.body.scrollWidth && !document.querySelector('#plot').innerHTML.includes('NaN')"
        )

    ready()
    assert f("#matrix button").count() == 172 and f("#period option").count() == 48
    assert "444.5 mm SWE" in f("#readout").inner_text()
    assert "437.1 mm SWE" in f("#readout").inner_text()
    f("#cursor").press("ArrowRight")
    assert f("#clock").inner_text() == "2022-04-02"
    f("#plot").hover(position={"x": 15, "y": 90})
    assert f("#clock").inner_text() == "2021-10-01"
    f("#pore").press("Space")
    assert f("#porekey").is_visible()
    f("#rubicon").click()
    ready()
    assert "355.6 mm SWE" in f("#readout").inner_text()
    for n in range(1, 9):
        f("#field").select_option(str(n))
        ready()
    f("#rain").click()
    ready()
    assert f("#field").input_value() == "1"
    assert f("#field option").nth(7).evaluate("option=>option.disabled")
    f("#peak").click()
    assert p.evaluate("pos===peak() && rows.length===48")
    f("#cursor").press("End")
    assert f("#clock").inner_text() == "2017-01-10 00:00"
    with p.expect_download() as task:
        f("#export").click()
    with task.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
        assert len(rows) == 48 and rows[-1]["hour_end_pst"] == "2017-01-10 00:00"
        assert sum(bool(r["obs_swe_mm"]) for r in rows) == 2
        assert (
            abs(
                sum(float(r["trial_release_mm"]) for r in rows)
                - p.evaluate("rows.reduce((a,r)=>a+r[idx(2,1)],0)")
            )
            < 1e-6
        )
    f("#worst").click()
    ready()
    assert p.evaluate("site===848 && period==='1984' && rows.length===366")
    f("#best").click()
    ready()
    assert p.evaluate("site===784")
    f('#matrix button[data-key="809/2023"]').press("Enter")
    ready()
    assert p.evaluate("site===809 && period==='2023'")
    f("#case").select_option("rst-daily")
    assert "123.64" in f("#metrics").inner_text()
    assert "113.70" in f("#paired").inner_text()
    if not offline:
        assert f("a.brand").last.get_attribute("href") == "../package.md.html"
        for link in ["../package.md.html", "README.md.html", "../melt/melt.html"]:
            assert p.request.get(
                f('a[href="' + link + '"]').first.evaluate("a=>a.href")
            ).ok
    if offline and width > 1000:
        assert p.evaluate("""async()=>{
            let n=0;
            for(const d of Object.values(data)) for(const [k,v] of Object.entries(d)){
              const buf=Uint8Array.from(atob(v),c=>c.charCodeAt(0));
              const a=await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
              if(k.length===4)n+=a.length;
              if(!a.every(r=>r.length===29 && r[2]>=0 && r[11]>=0 && r[20]>=0))return false
            }
            return n===62824
        }""")
    assert not issues, issues
    print(width, url, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path in [
            Path(__file__).resolve().with_name("enthalpy.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(b, path, width)
        b.close()
