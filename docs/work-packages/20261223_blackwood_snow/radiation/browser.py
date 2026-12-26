"""Exercise all survey pairs in the standalone file and the optional Pages copy."""

import csv
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def verify(browser, url, width):
    offline = url.startswith("file:")
    page = browser.new_page(viewport={"width": width, "height": 930}, offline=offline)
    page.set_default_timeout(10000)
    issues = []
    page.on("pageerror", lambda e: issues.append(str(e)))
    page.on("requestfailed", lambda r: issues.append(r.url))
    page.goto(url)
    f = page.locator
    page.wait_for_selector("#plot svg")
    assert "18,207" in f("#compare").inner_text()
    assert (
        "45.2 mm" in f("#focus").inner_text()
        and "71.8 to 79.3" in f("#focus").inner_text()
    )
    assert "94 of those 125" in f("#count").inner_text()
    f("#sample").select_option("rain")
    assert "4,007" in f("#compare").inner_text()
    f("#sample").select_option("day")
    assert "36.3" in f("#components").inner_text()
    f("#cursor").press("ArrowRight")
    assert page.evaluate("pos===85")
    f("#stress").select_option("wide")
    assert "16 of those 125" in f("#count").inner_text()
    f("#historyChoice").select_option("reflection")
    assert "19.7 mm" in f("#focus").inner_text()
    assert page.evaluate("pos===85")
    f("#plot").hover(position={"x": 6, "y": 45})
    assert page.evaluate("pos===0")
    f("#spring").press("Enter")
    page.wait_for_function("rows.length===216")
    assert "negative release" in f("#warning").inner_text()
    f("#historyChoice").select_option("hourly")
    f("#stress").select_option("base")
    with page.expect_download() as pending:
        f("#export").click()
    with pending.value.path().open() as stream:
        rows = list(csv.DictReader(stream))
        assert len(rows) == 216 and rows[0]["time"] == "2006-03-15 13:00"
        assert abs(sum(float(v["bulk_out"]) for v in rows) - 145.32) < 0.002
        assert abs(sum(float(v["q5"]) for v in rows) - 51.5) < 0.002
    f("#storm").click()
    page.wait_for_function('rows[0].time==="2005-12-29 13:00"')
    f("#prev").press("Space")
    page.wait_for_function('rows[0].time==="2005-12-20 13:00"')
    f("#year").select_option("1994")
    page.wait_for_function("index===0")
    assert f("#prev").is_disabled()
    assert f("#matches tbody tr").count() == 9
    assert page.evaluate("""async ()=>{
       if(pairs.length!==279)return false;
       for(const o of $('sample').options){
         $('sample').value=o.value;weather();
         if($('annual').innerHTML.includes("NaN")||document.body.scrollWidth>innerWidth)return false;
       }
       for(let i=0;i<pairs.length;i++){
         $('historyChoice').value=i%2?'reflection':'hourly';
         $('stress').value=i%3?'base':'wide';
         await select(i);
         const p=current(), r=rows.at(-1);
         if(rows.length!==p.hours || r.time!==p.end.slice(0,16))return false;
         if(Math.abs(r.cumulative_lw-p.lw_gap)>.000005*p.hours+.000001)return false;
         if(Math.abs(r.cumulative_min-(wide()?p.stress_low:p.min_gap))>.000005*p.hours+.000001)return false;
         if($('plot').innerHTML.includes("NaN")||document.body.scrollWidth>innerWidth)return false;
       }
       return $('next').disabled
    }""")
    if not offline:
        assert "b1ca340a" in f(".study-context").inner_text()
        assert f("a.brand").get_attribute("href") == "../package.md.html"
        for link in page.locator("a[href]").all():
            href = link.get_attribute("href")
            if not href.startswith(("http", "#")):
                assert page.request.get(link.evaluate("e=>e.href")).ok
    assert not issues, issues
    print("279 intervals OK", width, url)
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for path in [
            Path(__file__).resolve().with_name("radiation.html").as_uri(),
            *sys.argv[1:],
        ]:
            for width in (1360, 390):
                verify(b, path, width)
        b.close()
