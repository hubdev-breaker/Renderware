const {chromium}=require('playwright'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try{
 for(const name of process.argv.slice(2)){
  let errors=[];
  const page=await browser.newPage({viewport:{width:+process.env.WIDTH||800,height:+process.env.HEIGHT||596}});
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)})
  page.on('console',m=>{if(['error','warning'].includes(m.type())){console.error(m.text());if(m.type()==='error')errors.push(m.text())}})
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())})
  await page.goto(pathToFileURL(path.resolve(name)).href,{timeout:90000})
  await page.waitForFunction(()=>document.querySelector('#status').hidden||!document.querySelector('#status').textContent.startsWith('A preparar'),null,{timeout:60000})
  if(!await page.locator('#status').isHidden())throw Error(await page.locator('#status').innerText())
  const n=await page.locator('#views option').count()
  if(!process.env.SHOTS){
   for(const key of ['light','compact','adaptive','medium','maximum','compact','adaptive','bake','direct','indirect','total','bake']){
    await page.click('#'+key);await page.waitForFunction(()=>!document.querySelector('#medium').disabled)
   }
   if(await page.isVisible('#compare')){await page.click('#compare');await page.click('#exit')}
   if(await page.isVisible('#tour')){await page.click('#tour');await page.click('#reset')}
   await page.keyboard.down('w');await page.waitForTimeout(200);await page.keyboard.up('w');await page.click('#reset')
  }
  await page.addStyleTag({content:'body>:not(canvas){display:none!important}'})
  for(const i of (process.env.SHOTS||'0').split(',')){
   await page.evaluate(i=>{const menu=document.querySelector('#views');menu.value=i;menu.dispatchEvent(new Event('change'))},i)
   await page.waitForTimeout(320)
   await page.screenshot({path:(process.env.PREFIX||'/tmp/')+path.basename(name,'.html')+i+'.png'})
   const err=await page.evaluate(()=>document.querySelector('canvas').getContext('webgl2').getError())
   if(err)errors.push(err)
  }
  if(errors.length)throw Error(errors.join(' '))
  console.log(name,n,'views OK')
  await page.close()
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
