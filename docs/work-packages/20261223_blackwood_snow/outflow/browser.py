"""Manual browser verification of the standalone and optional served report."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(browser, url, width):
    offline = url.startswith("file:")
    p = browser.new_page(viewport={"width": width, "height": 940}, offline=offline)
    p.set_default_timeout(7000)
    issues = []
    p.on("pageerror", lambda e: issues.append(str(e)))
    p.on("requestfailed", lambda e: issues.append(e.url))
    p.goto(url)
    f = p.locator
    p.wait_for_selector("#plot svg")
    assert f("#time").inner_text() == "2005-12-31 04:00"
    assert "4.60 mm" in f("#readout").inner_text()
    assert "42.00" in f("#balance").inner_text()
    f("#cursor").press("ArrowRight")
    assert f("#time").inner_text() == "2005-12-31 05:00"
    f("#plot").hover(position={"x": 20, "y": 85})
    assert p.evaluate("pos===0")
    f("#first").press("Enter")
    assert p.evaluate("pos===24")
    f("#surface").press("Space")
    assert f("#surface").is_checked()
    f('[data-id="2002-03-26"]').click()
    assert "768 W" in f("#details").inner_text()
    f("#site").select_option("WFJ")
    assert f("#event option").count() == 40 and not f("#small").is_visible()
    assert "2013-04-16 13:00" in f("#time").inner_text()
    with p.expect_download() as task:
        f("#export").click()
    with task.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
        assert len(rows) == 58
        assert rows[24]["profile"] == "cold" and not rows[24]["rain_mm"]
        assert rows[24]["site"] == "WFJ" and float(rows[24]["min_snow_c"]) == -1
        assert abs(sum(float(r["q5_mm"]) for r in rows[24:34]) - 9.92) < 1e-8
    f('[data-id="2003-04-17"]').click()
    assert (
        "2.56 mm" in f("#note").inner_text()
        and "3 sensors" in f("#readout").inner_text()
    )
    f('[data-id="2011-04-02 13"]').click()
    assert "-160.88" in f("#balance").inner_text()
    f("#weather").select_option("dry")
    assert "3,588" in f("#counts").inner_text()
    f("#weather").select_option("rain")
    assert f("#counts td").nth(1).inner_text() == "21"
    f("#flow").select_option("ge1")
    assert f("#counts td").nth(1).inner_text() == "13"
    f("#station").select_option("WFJ")
    f("#weather").select_option("dry")
    assert f("#counts td").nth(1).inner_text() == "48"
    f("#flow").select_option("ge04")
    assert f("#counts td").nth(1).inner_text() == "106"
    assert p.evaluate("""()=>{
      if(events.length!==45||events.reduce((s,e)=>s+e.length,0)!==170)return false;
      for(const [i,e] of events.entries()){
        selectSite(e.site,i);
        if(rows.length!==48+Math.max(e.length,1) || rows[24].time!==e.start)return false;
        if(e.length && !rows.slice(24,24+e.length).every(r=>r.state==="cold" && r.q5>=.4 && (e.site==="WFJ"||r.q1>=.4)))return false;
        if($("plot").innerHTML.includes("NaN")||document.body.scrollWidth>innerWidth)return false;
      }
      return true
    }""")
    if not offline:
        for link in [
            "README.md.html",
            "../package.md.html",
            "../conduction/conduction.html",
        ]:
            assert p.request.get(
                f('a[href="' + link + '"]').first.evaluate("a=>a.href")
            ).ok
    assert not issues, issues
    print(url, width, "OK")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path in [
            Path(__file__).resolve().with_name("outflow.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in [1360, 390]:
                check(b, path, width)
        b.close()
