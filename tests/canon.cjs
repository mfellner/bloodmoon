// Canon fixtures from raw.pixls.us. Use numbered local filenames.
const assert = require('node:assert/strict')
const {readFile} = require('node:fs/promises')
const {createHash} = require('node:crypto')
const {resolve} = require('node:path')
const {chromium,webkit} = require('playwright')
const withSite = require('./site.cjs')
const sha = data=>createHash('sha256').update(data).digest('hex')
const raw = 'd4b29ab0f863787ecea183393fa44651ab801bbf62cf1bbeaf1a46acde60d987'
const rgb = 'f28423bd0429c72470f658b6266c482f29cde68d9580461c0e8f7f0451f61889'

async function check(p,base,mobile) {
  const by = id=>p.locator('#'+id)
  const click = id=>mobile ? by(id).tap() : by(id).click()
  async function open(id,filename) {
    const [chooser] = await Promise.all([p.waitForEvent('filechooser'),click('open')])
    if (filename) await chooser.setFiles({name:filename,mimeType:'application/fits',buffer:id})
    else await chooser.setFiles(resolve(process.argv[2],id+'.CR2'))
  }
  async function shown(name,format) {
    await p.waitForFunction(([n,f])=>document.getElementById('dimensions').textContent.includes(f) &&
      document.getElementById('title').textContent===n &&
      document.getElementById('canvas').width===3948 &&
      document.getElementById('cancel').hidden,[name,format])
  }
  async function download(purpose,expected) {
    await click('export')
    await by('source').selectOption(purpose)
    await by('filename').fill('canon-'+purpose)
    const [file] = await Promise.all([p.waitForEvent('download'),click('download')])
    assert.equal(file.suggestedFilename(),'canon-'+purpose+'.fits')
    const bytes=await readFile(await file.path())
    assert.equal(sha(bytes),expected)
    return bytes
  }
  p.setDefaultTimeout(75000)
  await p.goto(base+'/app/')
  await open(1616)
  await shown('1616.CR2','Mono')
  const sensor = await download('original',raw)
  for(const id of [2102,1182]) {
    await open(id)
    await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
    const error = await by('status').textContent()
    console.log(id,'refused',error)
    if (id===1182) assert.match(error,/12 MP/)
    await shown('1616.CR2','Mono')
  }
  await open(sensor,'reopened.fits')
  await shown('reopened.fits','Mono')
  await click('tab-process')
  await by('tool').selectOption('debayer')
  assert.equal(await by('bayer').inputValue(),'auto')
  await click('add')
  await shown('reopened.fits','RGB')
  await download('pipeline',rgb)
  await click('undo')
  await shown('reopened.fits','Mono')
}

withSite(async base=>{
  const fixtures = require('../tracking/canon.json')
  for (const id of [1616,2102,1182]) {
    const path = resolve(process.argv[2],id+'.CR2')
    assert.equal(sha(await readFile(path)),fixtures.find(row=>row.id===id).sha256)
  }
  for(const mobile of [false,true]) {
    const browser = mobile ? await webkit.launch() : await chromium.launch({channel:'chrome'})
    const viewport = mobile ? {width:390,height:844} : {width:1440,height:900}
    const p = await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
    try {
      await check(p,base,mobile)
      console.log(viewport.width,'CR2, failed files, reopen, auto color, undo and FITS passed')
    } catch (e) {
      console.error('Editor status',await p.locator('#status').textContent({timeout:1500}).catch(()=>''))
      throw e
    } finally { await browser.close() }
  }
}).catch(e=>{ console.error(e); process.exitCode = 1 })
