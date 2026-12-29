// End-to-end grouped stack in the generated editor. Fixtures are local.
const {chromium,webkit}=require('playwright')
const {createHash}=require('node:crypto')
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const path=require('node:path')
const withSite=require('./site.cjs')
const [directory,engine]=process.argv.slice(2)
const mobile=engine==='webkit'
const digest=bytes=>createHash('sha256').update(bytes).digest('hex')
const files=Array.from({length:50},(_,i)=>path.resolve(directory,'group-'+Math.floor(i/5)+'-'+i%5+'.fit'))
const hashInputs=async()=>{
  const results=[]
  for(const file of files)results.push(digest(await fs.readFile(file)))
  return results
}

async function trial(base,page,mode){
  page.setDefaultTimeout(15000)
  const id=name=>page.locator('#'+name)
  const click=name=>mobile?id(name).tap():id(name).click()
  const download=async key=>{
    const [item]=await Promise.all([page.waitForEvent('download',{timeout:90000}),click(key)])
    return fs.readFile(await item.path())
  }
  await page.goto(base+'/app/')
  await click('stack')
  await id('multi').setInputFiles(files,{timeout:60000})
  await id('cancel').waitFor({state:'hidden',timeout:60000})
  assert.equal(await page.locator('[id^=pickframe-]').count(),50)
  await id('preview').waitFor()
  const frame=await id('frameName').textContent()
  await click('workspace-2')
  await id('align').selectOption(mode==='weighted'?'off':'shift')
  await id('method').selectOption(mode)
  await id('groupByDate').selectOption('night')
  assert.equal(await id('stackError').textContent(),'')
  if(mode==='mean'){
    assert.ok((await download('calibratedReport')).equals(await fs.readFile(path.join(directory,'report.csv'))))
  }
  const phase=mode==='weighted'?'Measuring sky noise':'Registering'
  await click('integrate')
  await page.waitForFunction(label=>document.querySelector('#status').textContent.startsWith(label),phase,{timeout:60000})
  const start=performance.now()
  await click('cancel')
  await page.waitForFunction(()=>document.querySelector('#status').textContent==='Cancelled')
  const latency=performance.now()-start
  assert.ok(latency<=500)
  assert.equal(await id('frameName').textContent(),frame)
  assert.equal(await id('method').inputValue(),mode)
  assert.equal(await id('groupByDate').inputValue(),'night')
  if(mobile)await page.setViewportSize({width:844,height:390})
  const retry=performance.now()
  await click('integrate')
  await id('saveMaster').waitFor({timeout:90000})
  const elapsed=performance.now()-retry
  await click('saveMaster')
  const result=await download('download')
  assert.ok(result.equals(await fs.readFile(path.join(directory,mode+'.fit'))))
  console.log(engine,mode,'cancel ms',latency.toFixed(2),'retry ms',elapsed.toFixed(2),'exact',digest(result))
  if(mobile)await page.setViewportSize({width:390,height:844})
  await page.reload()
  await id('pick').setInputFiles({name:'saved.fit',mimeType:'application/fits',buffer:result})
  await page.waitForFunction(()=>!document.getElementById('cancel').offsetHeight && document.body.textContent.includes('saved.fit'))
}

withSite(async base=>{
  const before=await hashInputs()
  const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
  let page
  try{
    page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1400,height:850},isMobile:mobile,hasTouch:mobile})
    console.log(engine,browser.version())
    const issues=[]
    page.on('pageerror',err=>issues.push(err.message))
    page.on('request',req=>{
      if(req.method()!=='GET'||(!req.url().startsWith('blob:')&&new URL(req.url()).origin!==new URL(base).origin))
        issues.push('unexpected request')
    })
    for(const mode of ['weighted','mean'])await trial(base,page,mode)
    assert.deepEqual(issues,[])
    assert.deepEqual(await hashInputs(),before)
  }catch(e){
    if(page&&!page.isClosed())console.error(await page.evaluate(()=>['status','stackCount','stackError'].map(k=>document.getElementById(k)?.textContent)).catch(()=>[]))
    throw e
  }finally{await browser.close()}
}).catch(e=>{console.error(e.message.slice(0,400),e.stack.split('\n').filter(l=>l.includes('many_browser')).slice(0,2));process.exitCode=1})
