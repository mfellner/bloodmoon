// Browser checks on the public LCO controls. See tracking/lco-night.md.
const assert = require('node:assert/strict')
const {readFile} = require('node:fs/promises')
const {createHash} = require('node:crypto')
const {join,resolve} = require('node:path')
const {chromium,webkit} = require('playwright')
const withSite = require('./site.cjs')
const manifest = require('../tracking/lco-night.json')
const sha = data=>createHash('sha256').update(data).digest('hex')

async function check(p,base,mobile,files) {
  const by = id=>p.locator('#'+id)
  const tap = el=>mobile ? el.tap() : el.click()
  const click = id=>tap(by(id))
  const loaded = async name=>p.waitForFunction(value=>
    document.getElementById('title').textContent===value &&
    document.getElementById('canvas').width===2400 &&
    document.getElementById('cancel').hidden,name)
  async function save(expected) {
    const [download] = await Promise.all([p.waitForEvent('download'),click('download')])
    assert.equal(download.suggestedFilename(),expected)
    return readFile(await download.path())
  }
  async function open(path) {
    const [picker] = await Promise.all([p.waitForEvent('filechooser'),click('open')])
    await picker.setFiles(path)
  }
  p.setDefaultTimeout(30000)
  await p.goto(base+'/app/')
  await open(files[0])
  await loaded('100492869.fits.fz')
  assert.equal(await by('screen').getAttribute('aria-pressed'),'true')
  await click('export')
  await by('source').selectOption('original')
  assert.equal(await by('filename').inputValue(),'100492869-input')
  const output = await save('100492869-input.fits')
  assert.equal(sha(output),'10552f2f4254329311921a471a9205b3561218a50709031e3748954762475019')
  const truncated = (await readFile(files[1])).subarray(0,32000)
  for (const bad of [{name:'truncated.fits.fz',mimeType:'application/fits',buffer:truncated},files[2]]) {
    await open(bad)
    await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
    const error = await by('status').textContent()
    console.log('Refused',error)
    if (bad===files[2]) assert.match(error,/12 MP/)
    await loaded('100492869.fits.fz')
  }
  await open({name:'reopened.fits',mimeType:'application/fits',buffer:output})
  await loaded('reopened.fits')
  await click('stack')
  await by('multi').setInputFiles(files.slice(0,2))
  await p.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]')).filter(
    x=>x.textContent.includes('2400')).length===2)
  // Two biases as integration inputs. Test the mean, without calibration.
  for (const row of await p.locator('[id^=pickframe-]').all()) {
    await tap(row)
    assert.equal(await by('role').inputValue(),'B')
    await by('role').selectOption('L')
  }
  await click('workspace-2')
  await by('align').selectOption('off')
  await by('cancel').waitFor({state:'hidden'})
  await click('integrate')
  await click('saveMaster')
  await by('filename').fill('bias-pair.fits.fz')
  const master = await save('bias-pair.fits')
  // Both source headers agree. Check metadata separately from the independent
  // big-endian float32 NumPy mean of the two Astropy-decoded detector planes.
  const cards = master.subarray(0,2880).toString('ascii')
  assert.ok(cards.includes("CCDSEC  = '[1:9600,1:6422]'"))
  assert.ok(cards.includes("CCDSUM  = '1 1     '"))
  assert.ok(cards.includes("DETSEC  = 'UNKNOWN '"))
  assert.equal(sha(master.subarray(2880)),'cdc7844558ae5e3f714a2a0a439a6cf0bbcc01618af38b6925a780e9ae6ca36b')
  // Preserve the shared camera readout mode. Prove that this one 80-byte
  // card accounts for the complete difference from the previous export.
  const mode=Buffer.from("CONFMODE= 'central30x30'       / Camera mode configuration".padEnd(80))
  for (const input of files.slice(0,2)) {
    const source=await readFile(input)
    const at=source.indexOf(mode)
    assert.ok(at>=0 && at%80===0)
  }
  assert.ok(master.subarray(400,480).equals(mode))
  const prior=Buffer.concat([master.subarray(0,400),master.subarray(480,2880),Buffer.alloc(80,32),master.subarray(2880)])
  assert.equal(sha(prior),'2d2b4e47c3a332fc30ab8b86a708a7f535e39c7f1ef8c9d5b95d3004ce8ff6ca')
  assert.equal(sha(master),'4690ea26501b347941b3ade8c66cd6698d6b1c479757a24312ca43de27b8fb96')
}

withSite(async base=>{
  const files = []
  for (const id of [100492869,100492871,100512263]) {
    const file = resolve(join(process.argv[2],id+'.fits.fz'))
    assert.equal(sha(await readFile(file)),manifest.find(row=>row.id===id).sha256)
    files.push(file)
  }
  for (const mobile of [false,true]) {
    const browser = mobile ? await webkit.launch() : await chromium.launch({channel:'chrome'})
    const viewport = mobile ? {width:390,height:844} : {width:1440,height:900}
    const p = await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
    try {
      await check(p,base,mobile,files)
      console.log(viewport.width,'FZ uncompressed export, rejection, reopen and mean passed')
    } catch (e) {
      console.error('Editor status',await p.locator('#status').textContent({timeout:1500}).catch(()=>''))
      throw e
    } finally { await browser.close() }
  }
}).catch(e=>{ console.error(e); process.exitCode = 1 })
