// Optional browser smoke test. Supply Playwright, Chrome and an isolated local copy.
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
  await page.locator('[data-index="7"]').click();
  if(!(await page.locator('#detail').innerText()).includes('Section 8 '))throw Error('section button');
  await page.selectOption('#metric','7');
  await page.locator('#match').click();
  if(await page.locator('#grid').inputValue()!=='160')throw Error('transport');
  console.log(await page.evaluate(()=>{
   const counts=[];
   for(let i=0;i<nav.length;i++){
    show(i);
    let count=0;
    const selectors=Array.from(document.querySelectorAll('#controls select'));
    function visit(k){
     if(k<selectors.length){
      for(const opt of selectors[k].options){selectors[k].value=opt.value;visit(k+1)}
      return;
     }
     panes[i][3]();
     const result=el('result');
     if(/NaN|undefined|Infinity/.test(result.innerHTML)||!result.querySelector('table,#match'))throw Error(selectors.map(s=>s.value));
     count++;
    }
    visit(0);counts.push(count);
   }
   return counts;
  }));
  await page.setViewportSize({width:375,height:800});
  for(let i=0;i<5;i++){
   await page.locator('nav button').nth(i).click();
   if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('mobile width '+i);
  }
  if(requests.length!==1||errors.length)throw Error(JSON.stringify({requests,errors}));
  console.log('One local file, no page errors');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
