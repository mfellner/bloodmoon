// Exercise Date and Night with small real cutouts of both Teide readouts.
const assert = require('node:assert/strict')
const {execFileSync} = require('node:child_process')
const {createHash} = require('node:crypto')
const {mkdtemp,readFile,rm} = require('node:fs/promises')
const {tmpdir} = require('node:os')
const {join,resolve} = require('node:path')
const {chromium,webkit} = require('playwright')
const withSite = require('./site.cjs')
const catalog = require('../tracking/tenerife.json')

async function sample(root, cli, tmp) {
  const choose = (role,band,split,day) => catalog.find(r=>r.role===role && (!band || r.band===band)
    && r.split===split && (!day || r.time.slice(8,10)===day))
  const rows = ['V','B'].flatMap(band=>['12','13'].map(day=>choose('L',band,'development',day)))
  rows.push(choose('B','','calibration'),choose('D','','calibration'),
    choose('F','B','calibration'),choose('F','V','control'))
  const files=[]
  for(const r of rows) {
    const input=join(root,r.id+'.fits.fz')
    const file=join(tmp,r.id+'.fits')
    assert.equal(createHash('sha256').update(await readFile(input)).digest('hex'),r.sha256)
    execFileSync(cli,['process',input,file,'crop=500,600,96,64'])
    files.push(file)
  }
  // These explicitly modified copies are negative controls, not additional
  // sky observations. All originals stay read-only and outside the checkout.
  async function variant(index, name, key, value) {
    const data=await readFile(files[index])
    let changed=false
    for(let i=0;i<2880*4;i+=80) {
      const field=data.toString('ascii',i,i+8).trim()
      if(field==='END') break
      if(field==='TIME-OBS' && name==='no-time') data.write('COMMENT '.padEnd(80),i)
      if(field!==key) continue
      assert.equal(changed,false)
      data.write((key.padEnd(8)+'= '+value).padEnd(80),i)
      changed=true
    }
    assert.ok(changed,key)
    files.push({name:name+'.fits',mimeType:'application/fits',buffer:data})
  }
  for(const [index,name] of [[0,'prior-light'],[4,'prior-bias'],[5,'prior-dark']])
    await variant(index,name,'DATE-OBS',"'2026-05-01T22:30:00'")
  await variant(5,'orphan-dark','DATE-OBS',"'2026-05-16T22:30:00'")
  await variant(0,'no-time','DATE-OBS',"'2026-05-12'")
  await variant(0,'wrong-gain','GAIN','0.81')
  await variant(0,'wrong-light','EXPTIME','270')
  await variant(5,'wrong-dark','EXPTIME','270')
  await variant(0,'ambiguous','BMGRID',"'9600,6422,500,600,1,1'")
  return await Promise.all(files.map(async f=>typeof f==='string'?
    {name:require('node:path').basename(f),mimeType:'application/fits',buffer:await readFile(f)}:f))
}

async function check(p,base,touch,files) {
  const get=id=>p.locator('#'+id)
  const press=async el=>touch ? el.tap() : el.click()
  const click=id=>press(get(id))
  const inputs=p.locator('[id^=include-]')
  const flags=async()=>inputs.evaluateAll(items=>items.map(e=>Number(e.checked)).join(''))
  const pick=p.locator('[id^=pickframe-]')
  const pin=p.locator('[id^=pin-]')
  p.setDefaultTimeout(15000)
  await p.goto(base+'/app/')
  await click('stack')
  await get('multi').setInputFiles(files)
  await p.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]')).filter(
    x=>x.textContent.includes('96')).length===17)
  await click('workspace-2')
  await get('align').selectOption('shift')
  await get('groupByDate').selectOption('night')
  await click('workspace-0')
  const before=await flags()
  for (const [at,mask,text] of [[0,'11001100','No matching flats · 2 lights · 1 bias · 1 dark'],
                              [2,'00111110','2 lights · 1 bias · 1 dark · 1 flat']]) {
    await press(pin.nth(at+1))
    await press(pick.nth(at))
    await click('workspace-1')
    if (touch) await click('groupOnly')
    else {
      await get('groupOnly').press('Enter')
      assert.equal(await p.evaluate(()=>document.activeElement.id),'groupOnly')
    }
    assert.equal(await flags(),mask+'0'.repeat(9))
    const result=get('groupResult')
    assert.equal(await result.textContent(),text)
    assert.equal(await result.getAttribute('role'),'status')
    await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
    const visible=await result.evaluate(el=>{
      const r=el.getBoundingClientRect()
      const x=r.left+r.width/2
      const hits=[r.top+2,r.bottom-2].map(y=>document.elementFromPoint(x,y)===el)
      return [hits.every(Boolean),r.top,r.bottom,innerHeight]
    })
    assert.ok(visible[0],JSON.stringify(visible))
    await click('undoMatch')
    assert.equal(await flags(),before)
    assert.equal(await result.textContent(),'')
    await click('workspace-0')
    assert.equal(await pin.nth(at+1).getAttribute('aria-pressed'),'true')
  }
  await press(pin.nth(1))
  await press(pick.nth(0))
  await click('workspace-1')
  await click('nights')
  assert.equal(await flags(),'11001100111000000')
  assert.equal(await get('groupResult').textContent(),'No matching flats · 3 lights · 2 bias · 2 darks')
  await click('undoMatch')
  assert.equal(await flags(),before)
  for(const [index,why] of [[12,/UTC/],[16,/detector windows/]]) {
    await click('workspace-0')
    await press(pick.nth(index))
    await click('workspace-1')
    await click('groupOnly')
    assert.match(await get('status').textContent(),why)
    assert.equal(await flags(),before)
    assert.equal(await pin.nth(1).getAttribute('aria-pressed'),'true')
  }
}

withSite(async base=>{
  const tmp=await mkdtemp(join(tmpdir(),'night-sample-'))
  try {
    const files=await sample(resolve(process.argv[2]),resolve(process.argv[3]),tmp)
    for(const [browserType,touch,width,height] of [[chromium,false,1440,900],
      [webkit,true,390,844],[webkit,true,844,390],[chromium,true,320,568]]) {
      const browser=await browserType.launch(browserType===chromium?{channel:'chrome'}:{})
      try {
        const p=await browser.newPage({viewport:{width,height},isMobile:touch,hasTouch:touch})
        await check(p,base,touch,files)
        console.log(browserType.name(),width,height,'B and V report, pin, Undo passed')
      } finally {await browser.close()}
    }
  } finally {await rm(tmp,{recursive:true,force:true})}
}).catch(e=>{console.error(e);process.exitCode=1})
