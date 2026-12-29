// Local public-gallery checks. No external origin or retained image in reports.
const assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const {createReadStream}=require('node:fs')
const {readFile,mkdtemp,rm,writeFile}=require('node:fs/promises')
const {tmpdir}=require('node:os')
const {join,basename,resolve}=require('node:path')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')

async function digest(file){
  const h=createHash('sha256')
  for await(const bytes of createReadStream(file)) h.update(bytes)
  return h.digest('hex')
}

async function editor(browser,base,original,reference,expected,mobile,dir){
  const p=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1440,height:910},
    isMobile:mobile,hasTouch:mobile,acceptDownloads:true})
  const errors=[]
  p.on('pageerror',()=>errors.push('page error'))
  await p.route('**/*',route=>{
    const url=new URL(route.request().url())
    if (url.origin===base && route.request().method()==='GET') return route.continue()
    if (url.protocol==='blob:' || url.protocol==='data:') return route.continue()
    errors.push('nonlocal request')
    return route.abort()
  })
  const by=id=>p.locator('#'+id)
  const click=id=>mobile ? by(id).tap() : by(id).click()
  async function open(path){
    const [chooser]=await Promise.all([p.waitForEvent('filechooser'),click('open')])
    await chooser.setFiles(path)
  }
  async function showing(path){
    await p.waitForFunction(title=>document.getElementById('title').textContent===title &&
      document.getElementById('cancel').hidden && document.getElementById('canvas').width===2016,
      basename(path))
    assert.equal(await by('canvas').getAttribute('height'),'1342')
    assert.match(await by('dimensions').textContent(),/6048 × 4024 · Bayer overview/)
    assert.equal(await by('overviewHint').isVisible(),true)
    for (const id of ['actual','tab-measure','tab-process']) assert.equal(await by(id).isDisabled(),true)
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  p.setDefaultTimeout(45000)
  try {
    await p.goto(base+'/app/')
    assert.match(await by('pick').getAttribute('accept'),/\.arw/)
    assert.match(await by('multi').getAttribute('accept'),/\.arw/)
    await open(original)
    await showing(original)
    // The preference covers FITS only. Camera data starts linear on Mac and web.
    assert.equal(await by('screen').getAttribute('aria-pressed'),'false')
    if(mobile){
      await p.setViewportSize({width:844,height:390})
      await showing(original)
      await p.setViewportSize({width:390,height:844})
      await showing(original)
    }
    await click('screen')
    await p.waitForFunction(()=>document.getElementById('cancel').hidden &&
      document.getElementById('screen').getAttribute('aria-pressed')==='true')
    await open(reference)
    await by('cancel').waitFor({state:'visible'})
    await click('cancel')
    await showing(original)
    assert.match(await by('status').textContent(),/Cancelled/)
    await open(join(dir,'truncated.arw'))
    await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
    await showing(original)
    assert.match(await by('status').textContent(),/Sony|RAW|incomplete|truncated/i)
    await click('export')
    assert.equal(await by('source').isDisabled(),true)
    assert.equal(await by('source').inputValue(),'original')
    assert.equal(await by('format').inputValue(),'4')
    assert.match(await by('exportHint').textContent(),/6048 × 4024/)
    const [download]=await Promise.all([p.waitForEvent('download'),click('download')])
    assert.equal(download.suggestedFilename(),basename(original).replace(/\.arw$/i,'-input.fits'))
    const saved=join(dir,download.suggestedFilename())
    await download.saveAs(saved)
    assert.equal(await digest(saved),expected)
    await p.reload()
    await open(saved)
    await showing(saved)
    assert.equal(await by('screen').getAttribute('aria-pressed'),'true')
    await click('stack')
    await by('multi').setInputFiles([original,saved])
    await p.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]')).filter(
      x=>x.textContent.includes('6048')).length===2)
    assert.equal(await by('integrate').isDisabled(),true)
    assert.match(await by('stackError').textContent(),/Bayer overview/)
    assert.deepEqual(errors,[])
    console.log(mobile?'WebKit phone':'Chrome desktop',browser.version(),expected)
  } catch(e) {
    const state=await p.evaluate(()=>['title','dimensions','status','stackError'].map(id=>{
      const el=document.getElementById(id)
      return [id,el?.textContent?.length,el?.className]
    })).catch(()=>[])
    console.log('Control state',state)
    throw e
  } finally { await p.close() }
}

const [source,lab,target]=process.argv.slice(2)
assert.ok(!process.argv.some(arg=>arg.startsWith('https://')))
withSite(async base=>{
  const original=resolve(source), reference=resolve(lab,'detector.fit')
  const receipt=JSON.parse(await readFile(resolve(lab,'check.json')))
  assert.equal(await digest(original),receipt.input)
  assert.equal(await digest(reference),receipt.output)
  assert.ok(['chrome','webkit'].includes(target))
  const mobile=target==='webkit'
  const dir=await mkdtemp(join(tmpdir(),'bm-sony-'))
  try {
    const bytes=await readFile(original)
    await writeFile(join(dir,'truncated.arw'),bytes.subarray(0,-1),{flag:'wx'})
    const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
    try { await editor(browser,base,original,reference,receipt.output,mobile,dir) }
    finally { await browser.close() }
    assert.equal(await digest(original),receipt.input)
    assert.equal(await digest(reference),receipt.output)
  } finally { await rm(dir,{recursive:true}) }
}).catch(e=>{console.error(e);process.exitCode=1})
