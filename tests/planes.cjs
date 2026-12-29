// Use a fresh directory from tests/planes.py --keep. Real files optional.
const assert=require('node:assert/strict')
const {join,resolve,basename}=require('node:path')
const {readFile,mkdir}=require('node:fs/promises')
const {createHash}=require('node:crypto')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const root=resolve(process.argv[2])
const actual=process.argv[4]
const shots=process.argv[3]
const good=join(root,'observation.fits.fz')
const corrupt=join(root,'bad.fz')
const warning=join(root,'warning.fits.fz')

async function backend(){
  const {execute}=await import('../browser-host/task.mjs')
  const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
  const task=async(file,a,argument)=>execute(wasm,{files:[new Blob([await readFile(file)])],
    symbol:'bm_run',argument,a,b:0,header:8192,capacity:a===11?0:4*631*579+1048576})
  const [signature,w,h,...states]=JSON.parse((await task(good,11,'check')).message)
  assert.deepEqual([w,h,...states],['631','579','PASS','PASS','PASS'])
  const rounding=join(root,'rounding.fits.fz')
  const [stampRound]=JSON.parse((await task(rounding,11,'check')).message)
  const rounded=await task(rounding,12,'SCI\n'+stampRound)
  assert.equal(rounded.message,'PASS')
  assert.equal(hash(Buffer.from(rounded.bytes)),hash(await readFile(join(root,'rounding.fit'))))
  const versioned=join(root,'versioned.fits.fz')
  const [stamp,...metadata]=JSON.parse((await task(versioned,11,'check')).message)
  assert.deepEqual(metadata,[w,h,...states])
  assert.notEqual(stamp,signature)
  await assert.rejects(task(join(root,'bad-version.fz'),11,'check'))
  await assert.rejects(task(versioned,12,'SCI\n'+signature),/changed/i)
  await assert.rejects(task(corrupt,11,'check'))
  await assert.rejects(task(warning,12,'SCI\n'+signature),/changed/i)
  await assert.rejects(task(good,12,'CAT\n'+signature))
  for(const key of ['SCI','BPM','ERR']){
    const {bytes,message}=await task(good,12,key+'\n'+signature)
    assert.equal(message,'PASS')
    assert.equal(hash(Buffer.from(bytes)),hash(await readFile(join(root,key+'.fits'))))
    const explicit=await task(versioned,12,key+'\n'+stamp)
    assert.equal(explicit.message,'PASS')
    assert.equal(hash(Buffer.from(explicit.bytes)),hash(Buffer.from(bytes)))
  }
  console.log('Worker matched three CLI outputs, rejected malformed, changed and invalid inputs')
}

async function editor(p,base,mobile) {
  const by=id=>p.locator('#'+id)
  const click=x=>mobile?x.tap():x.click()
  const tap=id=>click(by(id))
  const idle=()=>by('cancel').waitFor({state:'hidden'})
  async function pick(path){
    const [chooser]=await Promise.all([p.waitForEvent('filechooser'),tap('planePick')])
    assert.equal(chooser.isMultiple(),false)
    await chooser.setFiles(path)
  }
  async function chosen(path){
    await pick(path)
    await p.waitForFunction(value=>document.getElementById('planeName').textContent.startsWith(value),basename(path))
    await idle()
  }
  async function save(key,name,ref,expect){
    await by('planeChoice').selectOption(key)
    await p.waitForFunction(k=>document.getElementById('planeSave').textContent.includes(k),key)
    const note=await by('planeCheck').textContent()
    assert.match(note,expect)
    const [dl]=await Promise.all([p.waitForEvent('download'),tap('planeSave')])
    assert.equal(dl.suggestedFilename(),name+'-'+key+'.fits')
    assert.equal(hash(await readFile(await dl.path())),hash(await readFile(ref)))
    await idle()
    assert.equal(await by('status').textContent(),key+' download · input checksum '+
      (note.includes('failed')?'failed':note.includes('verified')?'verified':'missing'))
  }
  p.setDefaultTimeout(25000)
  const external=[]
  p.on('request',req=>{if(!req.url().startsWith(base)&&!req.url().startsWith('blob:')&&!req.url().startsWith('data:'))external.push(req.method())})
  const downloads=[]
  p.on('download',item=>downloads.push(item.suggestedFilename()))
  const errors=[]
  p.on('pageerror',err=>errors.push(err.message))
  await p.goto(base+'/app/')
  await p.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
  const title=await by('title').textContent()
  const image=()=>by('canvas').evaluate(el=>el.toDataURL())
  const before=hash(await image())
  await tap('tab-measure')
  await click(by('observationTools').locator('summary'))
  await chosen(good)
  for(const key of ['SCI','BPM','ERR'])await save(key,'observation',join(root,key+'.fits'),/verified/)
  await pick(corrupt)
  await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
  await idle()
  assert.match(await by('planeName').textContent(),/observation.fits.fz/)
  await chosen(warning)
  await save('SCI','warning',join(root,'warning.fit'),/failed/)
  if(actual){
    const file=join(actual,process.argv[5]||'cpt1m013-fa01-20241213-0241-s91.fits.fz')
    await chosen(file)
    assert.equal(await p.evaluate(()=>document.activeElement.id),'planeChoice')
    await tap('planeSave')
    await tap('cancel')
    await idle()
    assert.match(await by('status').textContent(),/Cancelled/)
    assert.equal(downloads.length,4)
    for(const key of ['BPM','ERR','SCI']){
      await save(key,basename(file).split('.')[0],join(root,'real-'+key+'.fit'),key==='SCI'?/failed/:/No complete/)
    }
    assert.equal(downloads.length,7)
  }
  assert.equal(await by('title').textContent(),title)
  assert.equal(hash(await image()),before)
  for(const screen of (mobile?[[390,844],[844,390],[320,568],[568,320]]:[[1440,900],[760,590]])){
    const [width,height]=screen
    await p.setViewportSize({width,height})
    await by('planeSave').scrollIntoViewIfNeeded()
    const fit=await p.evaluate(()=>['planePick','planeChoice','planeSave','planeForget'].every(id=>{
      const e=document.getElementById(id)
      const r=e.getBoundingClientRect()
      return r.width>=44&&r.height>=44&&r.left>=0&&r.right<=innerWidth+1&&e.scrollWidth<=e.clientWidth+1
    }))
    if(shots)await p.screenshot({path:join(shots,width+'x'+height+'.png')})
    if(!fit)console.log(await p.evaluate(()=>['planePick','planeChoice','planeSave','planeForget'].map(k=>{
      const e=document.getElementById(k)
      const r=e.getBoundingClientRect()
      return [e.tagName,r.left,r.right,r.height,e.clientWidth,e.scrollWidth]
    })))
    assert.ok(fit,JSON.stringify(screen))
    for(const id of ['planePick','planeChoice','planeSave','planeForget']){
      await by(id).scrollIntoViewIfNeeded()
      const visible=await by(id).evaluate(el=>{
        const r=el.getBoundingClientRect()
        const owner=y=>el.contains(document.elementFromPoint(r.left+r.width/2,y))
        return owner(r.top+2)&&owner(r.bottom-2)
      })
      assert.ok(visible,id+' '+JSON.stringify(screen))
    }
  }
  await tap('planeForget')
  await by('planeOptions').waitFor({state:'hidden'})
  assert.equal(await p.evaluate(()=>document.activeElement.id),'planePick')
  assert.deepEqual(errors,[])
  assert.deepEqual(external,[])
  console.log(mobile?'WebKit':'Chrome','local selection, three exports, refusal, retry, checksum, photo, focus, layout passed')
}

withSite(async base=>{
  if(shots)await mkdir(shots)
  await backend()
  for(const mobile of [false,true]){
    const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
    const p=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1440,height:900},isMobile:mobile,hasTouch:mobile})
    try { await editor(p,base,mobile) }
    catch (e) { console.error('Editor status',await p.locator('#status').textContent({timeout:1500}).catch(()=>''));throw e }
    finally { await browser.close() }
  }
}).catch(e=>{console.error(e);process.exitCode=1})
