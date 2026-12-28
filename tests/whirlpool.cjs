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

// SHA-256 of the known public inputs, then of the two CLI exports.
const inputs = [
  ['Light0001.fits','fb99fbe1b591abf6c89f72e38cf904545dc2305d39dbf18247d087c91ea003bf'],
  ['Light0041.fits','36c51e0989fc4d23d29e9461ad70fb06cd5037f456ac0b8eb59c776a13e19b27']
]
const raw = '4e3c6e15daebaf2ea402ac7737295ac73a0512596f6a008ab614e7a41fcf3c05'
const color = '5030effe70dae72798e7eb89babeabf95127b177c32bd3e204127f9433371b26'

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
