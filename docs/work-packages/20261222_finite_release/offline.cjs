// Supply Playwright, Chrome and a local copy of release.html in an empty folder.
const {chromium}=require(process.argv[2]);
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({executablePath:process.argv[3],headless:true});
 try{
  const page=await browser.newPage({offline:true,viewport:{width:1080,height:840}});
  const errors=[],requests=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>requests.push(r.url()));
  await page.goto(pathToFileURL(process.argv[4]).href);
  if(process.argv[5])await page.screenshot({path:process.argv[5],fullPage:true});
  for(const width of [1080,375]){
   await page.setViewportSize({width,height:840});
   for(let i=0;i<6;i++){
    await page.locator('nav button').nth(i).click();
    const count=await page.evaluate(()=>{
     let count=0;
     function visit(k){
      const s=document.querySelectorAll('#controls select')[k];
      if(s){
       for(const opt of s.options){
        s.value=opt.value;
        s.dispatchEvent(new Event('change',{bubbles:true}));
        visit(k+1);
       }
       return;
      }
      const result=document.getElementById('result');
      if(/NaN|undefined|Infinity/.test(result.innerHTML)||!result.querySelector('table')||document.documentElement.scrollWidth>innerWidth)throw Error(result.innerText);
      count++;
     }
     visit(0);return count;
    });
    if(count!==[86,344,4,2,24,2][i])throw Error('Combination count '+count);
   }
  }
  if(requests.length!==1||errors.length)throw Error(JSON.stringify({requests,errors}));
  console.log('462 combinations, two widths, one local file, no page errors');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
