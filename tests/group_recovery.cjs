// Synthetic signed FITS. Exclude a row, pin a later light, identify the
// incompatible flat by the original row and fix only that inclusion.
const assert=require('node:assert/strict')
const {chromium,webkit}=require('playwright')
const {readFile,mkdtemp,writeFile,rm}=require('node:fs/promises')
const {spawnSync}=require('node:child_process')
const {tmpdir}=require('node:os')
const {join,resolve}=require('node:path')
const withSite=require('./site.cjs')

function exposure(name,kind,band,value,after=false) {
  const fields={SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:96,NAXIS2:64,
    OBJECT:"'Test'",INSTRUME:"'Camera'",GAIN:120,'SET-TEMP':-10,
    'DATE-OBS':after?"'2026-03-01T00:01:00'":"'2026-02-28T23:59:00'",
    IMAGETYP:"'"+kind+"'",FILTER:"'"+band+"'",EXPTIME:kind==='Flat Field'?2:60}
  const cards=Object.entries(fields).map(([k,v])=>
    (k.padEnd(8)+'= '+String(v).padStart(20)).padEnd(80))
  const header=Buffer.from((cards.join('')+'END').padEnd(2880))
  const data=Buffer.alloc(Math.ceil((96*64*4)/2880)*2880)
  for(let i=0;i<96*64;i++)data.writeFloatBE(value+(kind==='Light Frame'?i%16:0),i*4)
  return {name:name+'.fit',mimeType:'application/fits',buffer:Buffer.concat([header,data])}
}
const files=[
  exposure('omit','Light Frame','Ha',100),
  exposure('first','Light Frame','Ha',-20),
  exposure('wrong-flat','Flat Field','OIII',100),
  exposure('good-flat','Flat Field','Ha',200),
  exposure('reference','Light Frame','Ha',8,true)
]

async function cliCheck(cli,tmp) {
  const paths=files.map(f=>join(tmp,f.name))
  await Promise.all(files.map((f,i)=>writeFile(paths[i],f.buffer,{flag:'wx',mode:0o400})))
  const out=join(tmp,'master.fit')
  const flag='--masters=median:median:median:night'
  for(const args of [['calibrate','LLFF','mean',out],['registration','similarity','--roles=LLFF']]){
    const p=spawnSync(cli,[...args,flag,paths[4],paths[1],paths[2],paths[3]],{cwd:tmp})
    assert.equal(p.status,1)
    assert.match(p.stdout.toString()+p.stderr.toString(),/Input 3 · Choose a flat with the same FILTER/)
    await assert.rejects(readFile(out),{code:'ENOENT'})
  }
  const p=spawnSync(cli,['calibrate','LLF','mean',out,flag,paths[4],paths[1],paths[3]],{cwd:tmp})
  assert.equal(p.status,0,p.stderr.toString())
  for(let i=0;i<files.length;i++)assert.ok((await readFile(paths[i])).equals(files[i].buffer))
  return await readFile(out)
}

function checkSamples(buf) {
  const cards=buf.toString('ascii',0,2880)
  assert.match(cards,/BITPIX += +-32/)
  for(let i=0;i<96*64;i++)assert.equal(buf.readFloatBE(2880+4*i),-6+i%16)
}

async function test(base,browser,width,height,touch) {
  const page=await browser.newPage({viewport:{width,height},isMobile:touch,hasTouch:touch})
  page.setDefaultTimeout(9000)
  try {
    const id=name=>page.locator('#'+name)
    const row=(name,n)=>page.locator('[id^='+name+'-]').nth(n)
    const press=el=>touch?el.tap():el.click()
    const click=name=>press(id(name))
    const ready=async()=>id('cancel').waitFor({state:'hidden'})
    await page.goto(base+'/app/')
    await click('stack')
    await id('multi').setInputFiles(files)
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]'))
      .filter(el=>el.textContent.includes('96')).length===5)
    await ready()
    await press(row('pin',4))
    await press(row('include',0))
    await press(row('pickframe',1))
    await ready()
    await click('workspace-2')
    await id('align').selectOption('off')
    await id('groupByDate').selectOption('night')
    assert.ok(await id('integrate').isDisabled())
    assert.equal(await id('stackError').getAttribute('role'),'alert')
    assert.match(await id('stackError').textContent(),/Frame 3 · 2026-02-28 · Choose a flat with the same FILTER/)
    assert.equal(await id('frameName').textContent(),'first.fit')
    assert.equal(await id('inspectFailure').textContent(),'Review frame 3')
    const b=await id('inspectFailure').boundingBox()
    assert.ok(b && b.y>=0 && b.y+b.height<=height && b.x>=0 && b.x+b.width<=width,JSON.stringify(b))
    const layout=await page.evaluate(()=>{
      const box=n=>document.getElementById(n)
      const visibleH=n=>getComputedStyle(box(n)).display==='contents'?Infinity:box(n).getBoundingClientRect().height
      const pane=Math.min(visibleH('reviewScroll'),visibleH('reviewBody'))
      const inspect=box('inspectFailure')
      const run=box('integrate')
      const bottom=document.querySelector('footer').getBoundingClientRect().top
      return {pane,spills:[inspect,run,box('stackError')].filter(el=>el.scrollWidth>el.clientWidth+1 ||
        el.scrollHeight>el.clientHeight+1 || el.getBoundingClientRect().bottom>bottom+0.5).map(el=>el.id)}
    })
    assert.deepEqual(layout.spills,[])
    assert.ok(layout.pane>=60,JSON.stringify(layout))
    assert.equal(await id('stackError').getAttribute('aria-busy'),'false')
    await id('stackSummary').scrollIntoViewIfNeeded()
    await click('stackSummary')
    assert.equal(await id('workspace-2').getAttribute('aria-pressed'),'true')
    assert.equal(await id('reviewScroll').evaluate(el=>el.scrollTop),0)
    assert.equal(await id('reviewBody').evaluate(el=>el.scrollTop),0)
    if(touch)assert.ok(b.height>=44)
    if(touch)await click('inspectFailure')
    else await id('inspectFailure').press('Enter')
    await ready()
    assert.ok(await id('inspectFailure').isHidden())
    const focused=await row('pickframe',2).evaluate(el=>document.activeElement===el)
    assert.ok(focused,'Move focus to the incompatible flat')
    assert.equal(await id('frameName').textContent(),'wrong-flat.fit')
    const toggle=await row('include',2).locator('..').evaluate(el=>{
      el.scrollIntoView({block:'center',behavior:'instant'})
      const r=el.getBoundingClientRect()
      const a=document.getElementById('reviewTabs').getBoundingClientRect()
      const b=document.getElementById('runStack').getBoundingClientRect()
      return r.top>=a.bottom-0.1 && r.bottom<=b.top+0.1
    })
    assert.ok(toggle,'Frame inclusion must be fully visible')
    assert.ok(await row('include',2).isChecked())
    assert.ok(!(await row('include',0).isChecked()))
    assert.equal(await row('pin',4).getAttribute('aria-pressed'),'true')
    await press(row('include',2))
    assert.ok(await id('stackError').isHidden())
    assert.ok(await id('integrate').isEnabled())
    await click('integrate')
    await id('saveMaster').waitFor()
    await click('saveMaster')
    const download=page.waitForEvent('download')
    await click('download')
    checkSamples(await readFile(await (await download).path()))
    console.log(width,height,'group reason, review, pin, retry and signed master passed')
  } finally {await page.close()}
}

withSite(async base=>{
  const tmp=await mkdtemp(join(tmpdir(),'astro-groups-'))
  try {
    checkSamples(await cliCheck(resolve(process.argv[2]),tmp))
    for(const [type,width,height,touch] of [[chromium,1280,800,false],[chromium,760,590,false],
      [webkit,390,844,true],[webkit,844,390,true],[chromium,320,568,true],[webkit,568,272,true]]){
      const browser=await type.launch(type===chromium?{channel:'chrome'}:{})
      try {await test(base,browser,width,height,touch)}
      finally {await browser.close()}
    }
  } finally {await rm(tmp,{recursive:true,force:true})}
}).catch(e=>{console.error(e.message.slice(0,320),e.stack.split('\n').filter(l=>l.includes('group_recovery.cjs')).slice(0,2));process.exitCode=1})
