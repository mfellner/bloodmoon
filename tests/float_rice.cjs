// Run tests/float_rice.py with --keep, then pass that directory here.
const assert=require('node:assert/strict')
const {readFile}=require('node:fs/promises')
const {join,resolve}=require('node:path')
const {createHash}=require('node:crypto')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const root=resolve(process.argv[2])
const source=name=>join(root,name)

async function worker() {
  const {execute}=await import('../browser-host/task.mjs')
  const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
  const files=[]
  const keys=[]
  const common={symbol:'bm_run',a:4,b:93,header:8192,capacity:4*10243*77+16384}
  const run=files=>execute(wasm,{...common,argument:'mean,off\n',files})
  for(const [name,out] of [['mask.fz','mask.fit'],['field.fits.fz','field.fit'],
      ...[0,1,2].map(i=>['quantized'+i+'.fits.fz','science'+i+'.fit'])]){
    const f=new Blob([await readFile(source(name))])
    const result=await run([f])
    assert.equal(hash(Buffer.from(result.bytes)),hash(await readFile(source(out))))
    if(name.startsWith('quantized')){
      const {message}=await execute(wasm,{...common,files:[f],a:0,capacity:0,argument:'source-key'})
      keys.push(message)
      files.push(f)
    }
  }
  const expected=hash(await readFile(source('stack.fit')))
  assert.equal(hash(Buffer.from((await run(files)).bytes)),expected)
  const limited=files.map(f=>({size:f.size,slice:(i,j)=>f.slice(i,j)}))
  const streamed=await execute(wasm,{...common,symbol:'bm_ranges',files:limited,
    argument:'mean,off\nverify='+keys.join(''),ranges:16777216})
  assert.equal(hash(Buffer.from(streamed.bytes)),expected)
  await assert.rejects(run([new Blob([await readFile(source('bad.fz'))])]))
  console.log('CLI and Wasm matched on five images, packed stack and verified range stack')
}

async function editor(p,base,touch) {
  const el=id=>p.locator('#'+id)
  const click=id=>touch?el(id).tap():el(id).click()
  const wait=name=>p.waitForFunction(s=>document.getElementById('title').textContent===s &&
    document.getElementById('canvas').width===1024 && document.getElementById('cancel').hidden,name)
  async function open(path) {
    const [chooser]=await Promise.all([p.waitForEvent('filechooser'),click('open')])
    await chooser.setFiles(typeof path==='string'?source(path):path)
  }
  p.setDefaultTimeout(20000)
  await p.goto(base+'/app/')
  await open('field.fits.fz')
  await wait('field.fits.fz')
  assert.equal(await el('screen').getAttribute('aria-pressed'),'true')
  await open('bad.fz')
  await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
  await wait('field.fits.fz')
  await click('export')
  await el('source').selectOption('original')
  const [download]=await Promise.all([p.waitForEvent('download'),click('download')])
  const result=await readFile(await download.path())
  assert.equal(hash(result),hash(await readFile(source('field.fit'))))
  await open({name:'reopen.fit',mimeType:'application/fits',buffer:result})
  await wait('reopen.fit')
  console.log(p.viewportSize().width,'initial preview, failed replacement, exact linear export and reopen')
}

withSite(async base=>{
  await worker()
  for(const touch of [false,true]){
    const browser=touch?await webkit.launch():await chromium.launch({channel:'chrome'})
    const viewport=touch?{width:390,height:844}:{width:1440,height:900}
    const p=await browser.newPage({viewport,isMobile:touch,hasTouch:touch})
    try { await editor(p,base,touch) }
    catch (e) { console.error('Editor status',await p.locator('#status').textContent({timeout:1500}).catch(()=>''));throw e }
    finally { await browser.close() }
  }
}).catch(e=>{console.error(e);process.exitCode=1})
