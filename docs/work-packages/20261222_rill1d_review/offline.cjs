// Run a local copy using an installed Playwright module and Chrome.
const { chromium } = require(process.argv[2]);
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');
(async () => {
 const browser=await chromium.launch({executablePath:process.argv[3],headless:true});
 try {
  const page=await browser.newPage({offline:true});
  const errors=[], requests=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>requests.push(r.url()));
  await page.goto(pathToFileURL(process.argv[4]).href);
  for(const width of [1200,375]){
   await page.setViewportSize({width,height:900});
   for(const [mode,expected] of [['closest','5.03%'],['2','241.33%'],['3','148.40%'],['4','88.88%']]){
    await page.selectOption('#stress',mode);
    assert((await page.textContent('#score')).endsWith(expected));
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   }
   assert.equal(await page.locator('nav a').count(),9);
   assert.equal(await page.locator('#bars .row').count(),4);
   assert.equal(await page.locator('svg polyline').count(),2);
   assert(await page.evaluate(()=>[...document.querySelectorAll('nav a')].every(a=>document.getElementById(a.hash.slice(1)))));
   if(process.argv[5]&&width===1200){
    await page.evaluate(()=>window.scrollTo(0,0));
    await page.screenshot({path:process.argv[5]+'/page.png'});
    for(let i=0;i<2;i++) await page.locator("figure").nth(i).screenshot({path:process.argv[5]+'/plot'+i+'.png'});
   }
  }
  assert.deepEqual(errors,[]);
  assert.equal(requests.length,1);
  console.log("Nine sections, two figures, four strength selections and two widths passed offline.");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
