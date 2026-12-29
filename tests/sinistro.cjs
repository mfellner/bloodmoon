// Run sinistro_cli.py first. Optional second path is the original development FITS.
const assert=require('node:assert/strict')
const {readFile}=require('node:fs/promises')
const {join,resolve}=require('node:path')
const {createHash}=require('node:crypto')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const root=resolve(process.argv[2])

async function worker(inputs) {
  const {execute}=await import('../browser-host/task.mjs')
  const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
  const run=files=>execute(wasm,{symbol:'bm_run',a:4,b:93,header:8192,capacity:6*1024*1024,
    argument:'mean,off\n',files:files.map(b=>new Blob([b]))})
  for(const {raw,linear,bad} of inputs){
    assert.equal(hash(Buffer.from((await run([raw])).bytes)),hash(linear))
    const result=async f=>hash(Buffer.from((await run([f,f])).bytes))
    assert.equal(await result(raw),await result(linear))
    await assert.rejects(run([raw,bad]),/checksum/i)
  }
  console.log('Exact Wasm single image, packed mean and refusal of a damaged second frame',inputs.length)
}

async function editor(p,base,touch,{raw,linear,bad}) {
  const el=id=>p.locator('#'+id)
  const click=id=>touch?el(id).tap():el(id).click()
  const wait=name=>p.waitForFunction(s=>document.getElementById('title').textContent===s &&
    document.getElementById('canvas').width===1024 && document.getElementById('cancel').hidden,name)
  async function open(name,buffer) {
    const [chooser]=await Promise.all([p.waitForEvent('filechooser'),click('open')])
    await chooser.setFiles({name,buffer,mimeType:'application/fits'})
  }
  p.setDefaultTimeout(20000)
  await p.goto(base+'/app/')
  await open('first.fits.fz',raw)
  await wait('first.fits.fz')
  await open('damaged.fits.fz',bad)
  await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
  assert.match(await el('status').textContent(),/checksum/i)
  await wait('first.fits.fz')
  // Stop the live worker on its first cancellable event, even on a fast Mac.
  await el('cancel').evaluate(button=>{
    const observer=new MutationObserver(()=>{
      if(button.hidden)return
      observer.disconnect()
      button.click()
    })
    observer.observe(button,{attributes:true,attributeFilter:['hidden']})
  })
  await open('retry.fits.fz',raw)
  await p.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
  await wait('first.fits.fz')
  await open('retry.fits.fz',raw)
  await wait('retry.fits.fz')
  await click('export')
  await el('source').selectOption('original')
  const [download]=await Promise.all([p.waitForEvent('download'),click('download')])
  const result=await readFile(await download.path())
  assert.equal(hash(result),hash(linear))
  await open('reopen.fit',result)
  await wait('reopen.fit')
  console.log(p.viewportSize().width,'open, damaged replacement, cancel, retry, exact linear export and reopen')
}

withSite(async base=>{
  const inputs=[]
  async function add(path,out) {
    const raw=await readFile(path)
    const linear=await readFile(out)
    const bad=Buffer.from(raw)
    bad[bad.length-10000]^=1
    inputs.push({raw,bad,linear})
  }
  await add(join(root,'four.fits.fz'),join(root,'result.fit'))
  if(process.argv[3] && !process.argv[3].startsWith('https://'))
    await add(process.argv[3],join(root,'first','result.fit'))
  await worker(inputs)
  for(const touch of [false,true]){
    const browser=touch?await webkit.launch():await chromium.launch({channel:'chrome'})
    const viewport=touch?{width:390,height:844}:{width:1440,height:900}
    const p=await browser.newPage({viewport,isMobile:touch,hasTouch:touch})
    try { await editor(p,base,touch,inputs.at(-1)) }
    catch (e) { console.error('Editor status',await p.locator('#status').textContent({timeout:1500}).catch(()=>''));throw e }
    finally { await browser.close() }
  }
}).catch(e=>{console.error(e);process.exitCode=1})
