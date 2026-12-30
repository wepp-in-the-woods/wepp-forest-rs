// Run manually against the standalone file and the Pages preview.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
(async () => {
  const browser = await chromium.launch({headless:true});
  try {
    for (const url of process.argv.slice(2)) {
      for (const width of [1280,375]) {
        const page = await browser.newPage({ viewport: {width, height:900} });
        const errors=[];
        page.on('pageerror', err=>errors.push(String(err)));
        if(url.startsWith('file:')) await page.context().setOffline(true);
        await page.goto(url);
        assert.deepEqual(errors,[]);
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        assert.equal(await page.locator('#ofes tbody tr').count(),8);
        assert.match(await page.innerText('#strips'), /64.56/);
        await page.selectOption('#ratio','25');
        assert.match(await page.innerText('#effect'),/11.2%/);
        assert.match(await page.innerText('#dateNote'),/1986-03-08/);
        await page.locator('[data-site="BL456"]').click();
        await page.selectOption('#ratio','10');
        await page.locator('#site').focus();
        await page.keyboard.press('ArrowDown');
        assert.notEqual(await page.inputValue('#site'),'BL456');
        const options=await page.locator('#site option').allTextContents();
        for(let i=0;i<options.length;i++) {
          await page.selectOption('#site',{index:i});
          const n=['BL330','BL547'].includes(await page.inputValue('#site'))?3:4;
          assert.equal(await page.locator('#ledger tbody tr').count(),n);
          assert.equal(await page.locator('#annual polyline').count(),n);
        }
        await page.selectOption('#site','CE793');
        await page.selectOption('#metric','peak_m3_s');
        await page.selectOption('#year','1999');
        assert.match(await page.innerText('#at'),/1999/);
        await page.locator('#annual svg').click({position:{x:61,y:100}});
        assert.match(await page.innerText('#at'),/1980/);
        await page.click('#open');
        assert.equal(await page.locator('#ofes tbody tr').count(),5);
        await page.locator('[data-key="61829"]').first().click();
        assert.match(await page.innerText('#decision'),/70%/);
        await page.selectOption('#key','61718');
        assert.match(await page.innerText('#decision'),/61743/);
        await page.selectOption('#basin','BL');
        await page.click('#worst');
        assert.equal(await page.inputValue('#hill'),'549');
        for(const btn of await page.locator('button[data-file]').all()) {
          const [download]=await Promise.all([page.waitForEvent('download'),btn.click()]);
          const name=await btn.getAttribute('data-file');
          assert.equal(download.suggestedFilename(),'rs5-'+name+'.csv');
          const count=await page.evaluate(k=>data[k].length,name);
          assert.equal(fs.readFileSync(await download.path(),'utf8').trim().split('\n').length,count);
        }
        assert.deepEqual(errors,[]);
        console.log(url,width,options.length,'hills, controls and downloads passed');
        await page.close();
      }
    }
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
