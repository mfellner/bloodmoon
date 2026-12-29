// Input and expected files come from tests/registered_color_replay.py.
const assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const fs=require('node:fs/promises')
const path=require('node:path')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const hash=bytes=>createHash('sha256').update(Buffer.from(bytes)).digest('hex')
const root=path.resolve(process.argv[2])
const files=[0,6,9,15].map(i=>path.join(root,'light-'+String(i).padStart(2,'0')+'.fit'))
const read=async name=>fs.readFile(path.join(root,name))
const hashes=()=>Promise.all(files.map(async file=>hash(await fs.readFile(file))))

async function modules(expected){
  const {execute}=await import('../build/site/host/task.mjs')
  const sources=await Promise.all(files.map(async file=>new Blob([await fs.readFile(file)])))
  for(const name of ['web','site']){
    const wasm=await WebAssembly.compile(await fs.readFile('build/'+name+'/engine.wasm'))
    const key=async file=>(await execute(wasm,{files:[file],symbol:'bm_run',
      argument:'source-key',a:0,b:0,header:8192,capacity:0})).message
    const keys=(await Promise.all(sources.map(key))).join('')
    const options={files:sources,a:4,b:93,capacity:12*768*768+8388608,header:8192}
    const packed=await execute(wasm,{...options,symbol:'bm_run',argument:'mean,similarity\n'})
    assert.equal(hash(packed.bytes),expected)
    const ranged=await execute(wasm,{...options,symbol:'bm_ranges',argument:'mean,similarity\nverify='+keys,
      ranges:16777216})
    assert.equal(hash(ranged.bytes),expected)
    console.log(name,'packed and ranged means match',expected)
  }
}

async function editor(page,base,mobile,expected,registration) {
  const by=id=>page.locator('#'+id)
  const click=id=>mobile ? by(id).tap() : by(id).click()
  const download=async id=>{
    const [item]=await Promise.all([page.waitForEvent('download'),click(id)])
    return fs.readFile(await item.path())
  }
  const ready=async()=>{
    await by('cancel').waitFor({state:'hidden'})
    assert.equal(await by('stackError').textContent(),'')
  }
  page.setDefaultTimeout(30000)
  await page.goto(base+'/app/')
  await click('stack')
  await by('multi').setInputFiles(files)
  await page.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]'))
    .filter(x=>x.textContent.includes('768')).length===4)
  await ready()
  const pin=page.locator('[id^=pin-]').first()
  if(await pin.getAttribute('aria-pressed')!=='true')await (mobile?pin.tap():pin.click())
  const selected=page.locator('[id^=pickframe-]').nth(1)
  await (mobile?selected.tap():selected.click())
  await page.waitForFunction(()=>document.getElementById('frameName').textContent==='light-06.fit')
  await ready()
  await click('workspace-2')
  await by('align').selectOption('similarity')
  await by('method').selectOption('mean')
  const csv=await download('alignmentReport')
  assert.equal(String(csv).trim(),String(registration).trim())
  await ready()
  await click('integrate')
  await by('cancel').waitFor({state:'visible'})
  const size=page.viewportSize()
  await page.setViewportSize(mobile?{width:844,height:390}:{width:760,height:590})
  const start=performance.now()
  await click('cancel')
  await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
  const ms=performance.now()-start
  assert.ok(ms<=500,'cancel took '+ms+' ms')
  assert.equal(await by('frameName').textContent(),'light-06.fit')
  assert.equal(await by('align').inputValue(),'similarity')
  assert.equal(await pin.getAttribute('aria-pressed'),'true')
  await page.setViewportSize(size)
  await click('integrate')
  await by('saveMaster').waitFor()
  await click('saveMaster')
  await by('filename').fill('registered-color')
  const master=await download('download')
  assert.equal(hash(master),expected)
  await page.reload()
  const [picker]=await Promise.all([page.waitForEvent('filechooser'),click('open')])
  await picker.setFiles({name:'reopen.fits',mimeType:'application/fits',buffer:master})
  await page.waitForFunction(()=>document.getElementById('title').textContent==='reopen.fits')
  await by('cancel').waitFor({state:'hidden'})
  await click('export')
  await by('source').selectOption('original')
  assert.equal(hash(await download('download')),expected)
  console.log(size.width,'report, cancel ms',ms.toFixed(2),'pin, selection, retry, export and reopen match')
}

withSite(async base=>{
  const receipt=JSON.parse(await read('replay.json'))
  const expected=receipt.versions[1].direct
  const report=await read('registration.csv')
  assert.equal(hash(report),receipt.registration)
  assert.deepEqual(await hashes(),receipt.inputs)
  await modules(expected)
  for(const mobile of [false,true]){
    const browser=mobile ? await webkit.launch() : await chromium.launch({channel:'chrome'})
    try{
      const viewport=mobile?{width:390,height:844}:{width:1440,height:900}
      const page=await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
      const warnings=[]
      page.on('request',req=>{
        if(req.method()!=='GET'||(!req.url().startsWith('blob:')&&new URL(req.url()).origin!==new URL(base).origin))
          warnings.push('unexpected request')
      })
      page.on('pageerror',()=>warnings.push('page error'))
      try { await editor(page,base,mobile,expected,report) }
      catch(e){
        console.error(await page.evaluate(()=>['status','stackError','stackCount'].map(k=>document.getElementById(k)?.textContent)))
        throw e
      }
      assert.deepEqual(warnings,[])
      assert.deepEqual(await hashes(),receipt.inputs)
    } finally { await browser.close() }
  }
}).catch(e=>{console.error(e);process.exitCode=1})
