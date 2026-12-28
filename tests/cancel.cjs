// Run with the Holomon directory and the CLI built from the same commit.
const {chromium,webkit} = require('playwright')
const {execFileSync} = require('node:child_process')
const {createHash} = require('node:crypto')
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const withSite = require('./site.cjs')
const manifest = require('../tracking/holomon.json')

async function trial(base,engine,width,height,files,expected) {
  const browser = await engine.launch(engine===chromium ? {channel:'chrome'} : {})
  try {
    const mobile = width<900
    const page = await browser.newPage({viewport:{width,height},hasTouch:mobile,isMobile:mobile})
    page.setDefaultTimeout(15000)
    const control = id => page.locator('#'+id)
    const press = id => mobile ? control(id).tap() : control(id).click()
    await page.goto(base+'/app/')
    await press('stack')
    await control('multi').setInputFiles(files)
    await page.waitForFunction(count=>Array.from(document.querySelectorAll('[id^=desc-]'))
      .filter(el=>el.textContent.includes('1688')).length===count,files.length)
    await press('workspace-2')
    await control('align').selectOption('off')
    await control('groupByDate').selectOption('all')
    await control('cancel').waitFor({state:'hidden'})
    await press('integrate')
    const start = Date.now()
    await press('cancel')
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
    const ack = Date.now()-start
    assert.ok(ack<=500,'Cancel acknowledgement took '+ack+' ms')
    await page.evaluate(()=>{
      document.getElementById('integrate').addEventListener('click',()=>{
        const button = document.getElementById('cancel')
        const frames = []
        window.cancelSamples = frames
        function observe() {
          if (button.hidden) return
          const {x,y,width,height} = button.getBoundingClientRect()
          frames.push({x,y,width,height,hit:button.contains(document.elementFromPoint(x+width/2,y+height/2)),
            text:document.getElementById('status').textContent})
          requestAnimationFrame(observe)
        }
        requestAnimationFrame(observe)
      },{once:true,capture:true})
    })
    await press('integrate')
    await press('saveMaster')
    await control('filename').fill('night-retry')
    const [download] = await Promise.all([page.waitForEvent('download'),press('download')])
    assert.equal(download.suggestedFilename(),'night-retry.fits')
    assert.ok(expected.equals(await fs.readFile(await download.path())),'Different master after retry')
    const frames = await page.evaluate(()=>window.cancelSamples)
    assert.ok(frames.length>1 && new Set(frames.map(f=>f.text)).size>=2,'Need distinct progress messages')
    const drift = Math.max(...frames.map(f=>Math.hypot(f.x-frames[0].x,f.y-frames[0].y)))
    console.log(engine.name(),width,height,'Cancel ms',ack,'frames',frames.length,'drift px',drift)
    assert.ok(frames.every(f=>f.hit && (!mobile || (f.width>=44 && f.height>=44))))
    assert.ok(drift<=1,'Cancel moved as progress changed')
  } finally { await browser.close() }
}

withSite(async base=>{
  const [dir,cli] = process.argv.slice(2)
  const files = []
  const names = Array.from({length:9},(_,i)=>'hatp16b-'+(309+i)+'.fit')
  for (const name of [...names,'reduction-001dark.fit']) {
    const file = path.resolve(dir,name)
    assert.equal(createHash('sha256').update(await fs.readFile(file)).digest('hex'),
      manifest.find(row=>row[0]===name)[1])
    files.push(file)
  }
  const scratch = await fs.mkdtemp(path.join(os.tmpdir(),'moon-cancel-'))
  try {
    const master = path.join(scratch,'master.fits')
    execFileSync(cli,['calibrate','LLLLLLLLLD','mean',master,...files])
    const expected = await fs.readFile(master)
    for (const [engine,w,h] of [[webkit,390,844],[webkit,844,390],[chromium,1440,900],
      [chromium,320,568]]) await trial(base,engine,w,h,files,expected)
  } finally { await fs.rm(scratch,{recursive:true,force:true}) }
}).catch(e=>{ console.error(e);process.exitCode=1 })
