// Reproduce the two-light browser workflow in tracking/bayer.md.
const assert = require('node:assert/strict')
const {createHash} = require('node:crypto')
const {createReadStream} = require('node:fs')
const {join} = require('node:path')
const {chromium,webkit} = require('playwright')
const withSite = require('./site.cjs')

async function digest(file) {
  const sha = createHash('sha256')
  for await (const part of createReadStream(file)) sha.update(part)
  return sha.digest('hex')
}

// SHA-256 of the known public inputs, then of the two CLI exports with ISO 500.
const inputs = [
  ['Light0001.fits','fb99fbe1b591abf6c89f72e38cf904545dc2305d39dbf18247d087c91ea003bf'],
  ['Light0041.fits','36c51e0989fc4d23d29e9461ad70fb06cd5037f456ac0b8eb59c776a13e19b27']
]
const raw = '461749413f367e9dabec73f7ad35bcede988eb3e80ed164d89c42836fef772b6'
const color = '784437070884150de63d08eaa4a74a5ce2cf2e84184ad60df4824ecb50232079'

// Prove that the one extra FITS card accounts for the entire change from
// the two previously verified downloads, including Undo. Leave the file alone.
async function comparePrevious(file,expected) {
  const {readFile} = require('node:fs/promises')
  const bytes = await readFile(file)
  const card = Buffer.from('ISOSPEED=                  500'.padEnd(80))
  const header = bytes.subarray(0,2880)
  const at = header.indexOf(card)
  assert.ok(at >= 0 && at % 80 === 0)
  const original = createHash('sha256')
    .update(header.subarray(0,at)).update(header.subarray(at+80))
    .update(' '.repeat(80)).update(bytes.subarray(2880))
  assert.equal(original.digest('hex'),expected === raw
    ? 'c72a9ce645b29e31bbd1d8b18f7ea0da5e79c85758c784c546c7721d32fc17e6'
    : '885e5759d6782be95317b472210ec5bcda2d1f80f03d4cfbc0ad1af446481eff')
}

async function check(p,base,mobile,files) {
  const by = id=>p.locator('#'+id)
  const click = id=>mobile ? by(id).tap() : by(id).click()
  const rendered = async planes=>{
    await p.waitForFunction(value=>document.getElementById('dimensions').textContent.includes(value)
      && document.getElementById('canvas').width===3056,planes)
    await by('cancel').waitFor({state:'hidden'})
  }
  async function save(name,expected) {
    await by('filename').fill(name)
    const [download] = await Promise.all([p.waitForEvent('download'),click('download')])
    assert.equal(download.suggestedFilename(),name+'.fits')
    const file = await download.path()
    assert.equal(await digest(file),expected)
    if (expected === raw || expected === color) await comparePrevious(file,expected)
    return file
  }
  p.setDefaultTimeout(45000)
  await p.goto(base+'/app/')
  await click('stack')
  await by('multi').setInputFiles(files)
  await p.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]')).filter(
    x=>x.textContent.includes('3056')).length===2)
  await click('workspace-2')
  await by('align').selectOption('off')
  await by('cancel').waitFor({state:'hidden'})
  await click('integrate')
  await click('saveMaster')
  const file = await save('m51-raw',raw)
  await p.reload()
  await p.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
  const [picker] = await Promise.all([p.waitForEvent('filechooser'),click('open')])
  const {readFile} = require('node:fs/promises')
  await picker.setFiles({name:'reopen.fits',mimeType:'application/fits',buffer:await readFile(file)})
  await rendered('Mono')
  await click('tab-process')
  await by('tool').selectOption('debayer')
  assert.equal(await by('bayer').inputValue(),'auto')
  await click('add')
  await rendered('RGB')
  await click('export')
  await by('source').selectOption('pipeline')
  await save('m51-color',color)
  await click('undo')
  await rendered('Mono')
  assert.ok(await by('redo').isEnabled())
  await click('export')
  await by('source').selectOption('pipeline')
  await save('m51-undo',raw)

  // A single real light has a legacy celestial rotation and Bayer metadata.
  // Crop it before turning the detector. Compare every exported FITS byte
  // with the independent CLI run verified in tests/coordinates.py.
  await p.reload()
  await p.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
  const [source] = await Promise.all([p.waitForEvent('filechooser'),click('open')])
  await source.setFiles(files[0])
  await rendered('Mono')
  await click('tab-process')
  await by('tool').selectOption('crop')
  for(const [id,n] of Object.entries({left:111,top:239,width:2789,height:1600})) await by(id).fill(String(n))
  await click('add')
  const ready=async width=>{
    await p.waitForFunction(w=>document.getElementById('canvas').width===w,width)
    await by('cancel').waitFor({state:'hidden'})
  }
  await ready(2789)
  await click('angle-1')
  await ready(1600)
  await click('export')
  await by('source').selectOption('pipeline')
  const turned=await save('turned','a361564539db8efd043742202910105289d8b748d1e8b1fe330dd28498efd807')
  await click('undo')
  await ready(2789)
  await click('export')
  await by('source').selectOption('pipeline')
  await save('cropped','5d09d8b71f0583f44917322050978633192e6df986cd9996a2a7ff569ca9093e')
  await p.reload()
  await p.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
  const [reopen] = await Promise.all([p.waitForEvent('filechooser'),click('open')])
  await reopen.setFiles({name:'turned.fits',mimeType:'application/fits',buffer:await readFile(turned)})
  await ready(1600)
  console.log('M51 crop, turn, Undo and reopen with WCS matched CLI')

  // Register two full raw exposures on fixed stars. The exported FITS
  // must retain the first plate while the resampled result is RGB.
  await p.reload()
  await p.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
  await click('stack')
  await by('multi').setInputFiles(files)
  await p.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]')).filter(
    x=>x.textContent.includes('3056')).length===2)
  await click('workspace-2')
  await by('align').selectOption('shift')
  await by('cancel').waitFor({state:'hidden'})
  await click('integrate')
  await click('saveMaster')
  await save('m51-registered','ac0b41fb75a0f9de6f1cd7daac6c9723edead0658b7f9d93590483b8fa4e2782')
  console.log('Registered M51 RGB and sky solution matched CLI')
}

withSite(async base=>{
  const files = []
  for (const [name,sha] of inputs) {
    const path = join(process.argv[2],name)
    assert.equal(await digest(path),sha)
    files.push(path)
  }
  for (const mobile of [false,true]) {
    const browser = mobile ? await webkit.launch() : await chromium.launch({channel:'chrome'})
    try {
      const viewport = mobile ? {width:390,height:844} : {width:1440,height:900}
      const p = await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
      await check(p,base,mobile,files)
      console.log(viewport.width,'raw master, reopen, RGB export, Undo and linear export matched')
    } finally { await browser.close() }
  }
}).catch(e=>{ console.error(e); process.exitCode = 1 })
