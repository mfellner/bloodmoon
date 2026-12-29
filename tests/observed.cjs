// Run after observed.py --keep. Optional fields use standard_reports.py output.
const assert=require('node:assert/strict')
const {join,resolve,basename}=require('node:path')
const {readFile,mkdir,writeFile}=require('node:fs/promises')
const {createHash}=require('node:crypto')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const root=resolve(process.argv[2])
const shots=resolve(process.argv[3])
const [originals,reports,split='development']=process.argv.slice(4)
const pairs=[{image:join(root,'valid.fits.fz'),table:join(root,'valid.csv'),expected:join(root,'expected.csv')}]

async function setup(){
  await mkdir(shots)
  if(originals){
    const plan=JSON.parse(await readFile('tracking/standards-plan.json','utf8'))
    const records=JSON.parse(await readFile(join(reports,'results.json'),'utf8'))
    assert.equal(records.observation,true)
    assert.equal(records.split,split)
    assert.equal(records.radius,6)
    for(const [name,field] of Object.entries(plan)){
      if(field.split!==split)continue
      for(const row of field.frames){
        const label=name+'-'+row.FILTER
        const data=records.fields[name][row.FILTER].original
        pairs.push({image:join(originals,row.filename),table:join(reports,label+'.csv'),
          expected:data.exit?null:join(reports,label+'-original.csv'),checks:data.checks})
      }
    }
    assert.equal(pairs.length,split==='development'?5:9)
  }
}

async function worker(){
  const {execute}=await import('../browser-host/task.mjs')
  const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
  const task=async(paths,a,argument)=>execute(wasm,{files:await Promise.all(paths.map(async p=>new Blob([await readFile(p)]))),
    symbol:'bm_run',argument,a,b:0,header:8192,capacity:a===11?0:131072})
  const small={image:join(root,'small.fits.fz'),table:join(root,'small.csv'),expected:join(root,'small-expected.csv')}
  for(const {image,table,expected} of [...pairs,small]){
    const [sign]=JSON.parse((await task([image],11,'check')).message)
    if(image===pairs[0].image){
      await assert.rejects(task([image,table],13,'6\n'+'0'.repeat(64)),/changed/i)
      await assert.rejects(task([image],13,'6\n'+sign))
      await assert.rejects(task([image,table,table],13,'6\n'+sign))
      await assert.rejects(task([image,join(root,'alias.csv')],13,'6\n'+sign))
      await assert.rejects(task([image,table],13,'2\n'+sign))
      for(const name of ['linear','units','variance']){
        const bad=join(root,name+'.fits.fz')
        const [digest]=JSON.parse((await task([bad],11,'check')).message)
        await assert.rejects(task([bad,table],13,'6\n'+digest),/linear range|one-sigma/)
      }
    }
    if(!expected){await assert.rejects(task([image,table],13,'6\n'+sign));continue}
    const result=await task([image,table],13,'6\n'+sign)
    assert.match(result.message,/^\d+,\d+,\d+[.]\d{3}$/)
    const actual=Buffer.from(result.bytes)
    const ref=await readFile(expected)
    if(!actual.equals(ref)){
      await writeFile(join(shots,basename(image)+'-wasm.csv'),actual)
      const idx=ref.findIndex((byte,i)=>actual[i]!==byte)
      console.log('first difference',basename(image),idx,ref.subarray(idx-16,idx+20).toString(),actual.subarray(idx-16,idx+20).toString())
    }
    assert.equal(hash(actual),hash(ref))
    console.log('Wasm matched CLI',basename(image),actual.length,hash(actual))
  }
}

async function editor(p,base,mobile) {
  const by=id=>p.locator('#'+id)
  const click=x=>mobile?x.tap():x.click()
  const tap=id=>click(by(id))
  const idle=()=>by('cancel').waitFor({state:'hidden'})
  async function pick(id,path){
    const [chooser]=await Promise.all([p.waitForEvent('filechooser'),tap(id)])
    assert.equal(chooser.isMultiple(),false)
    await chooser.setFiles(path)
  }
  async function chosen(path){
    await pick('planePick',path)
    await p.waitForFunction(value=>document.getElementById('planeName').textContent.startsWith(value),basename(path))
    await idle()
  }
  p.setDefaultTimeout(25000)
  const external=[],errors=[],downloads=[]
  p.on('request',req=>{if(!req.url().startsWith(base)&&!req.url().startsWith('blob:')&&!req.url().startsWith('data:'))external.push(req.method())})
  p.on('pageerror',err=>errors.push(err.message))
  p.on('download',item=>downloads.push(item.suggestedFilename()))
  await p.goto(base+'/app/')
  await p.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
  const title=await by('title').textContent()
  const pixels=async()=>{
    await idle()
    return by('canvas').evaluate(async el=>{
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
      return el.toDataURL()
    })
  }
  const original=hash(await pixels())
  await by('number-2').fill('-1')
  await by('number-2').press('Enter')
  const edited=hash(await pixels())
  assert.notEqual(edited,original)
  await tap('screen')
  const before=hash(await pixels())
  assert.notEqual(before,edited)
  await tap('tab-measure')
  await click(by('observationTools').locator('summary'))
  let count=0
  for(const pair of pairs){
    await chosen(pair.image)
    if(pair===pairs[0]){
      await by('radius').fill('2')
      await tap('observedPick')
      await p.waitForFunction(()=>document.activeElement.id==='radius')
      assert.match(await by('status').textContent(),/3–32/)
      await by('radius').fill('6')
      await pick('observedPick',join(root,'duplicate.csv'))
      await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
      await idle()
      assert.equal(downloads.length,0)
      assert.match(await by('planeName').textContent(),/valid.fits.fz/)
    }
    if(pair===pairs[1]){
      await pick('observedPick',pair.table)
      await tap('cancel')
      await idle()
      assert.match(await by('status').textContent(),/Cancelled/)
      assert.equal(downloads.length,count)
    }
    if(pair.expected){
      const [dl]=await Promise.all([p.waitForEvent('download'),pick('observedPick',pair.table)])
      await idle()
      assert.equal(dl.suggestedFilename(),basename(pair.image).split('.')[0]+'-photometry.csv')
      assert.equal(hash(await readFile(await dl.path())),hash(await readFile(pair.expected)))
      const details=await by('observedResult').textContent()
      assert.match(details,/6 px .*references.*excluded.*RMS/)
      if(pair.checks)assert.equal(details.includes('Verify the original'),pair.checks.some(c=>c!=='PASS'))
      assert.equal(await p.evaluate(()=>document.activeElement.id),'observedPick')
      ++count
      if(pair===pairs[0]){
        await pick('observedPick',join(root,'duplicate.csv'))
        await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
        await idle()
        assert.equal(await by('observedResult').textContent(),details)
        assert.equal(hash(await readFile(await dl.path())),hash(await readFile(pair.expected)))
      }
    } else {
      await pick('observedPick',pair.table)
      await p.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
      await idle()
    }
    assert.equal(downloads.length,count)
    assert.equal(await by('title').textContent(),title)
    assert.equal(hash(await pixels()),before)
  }
  await tap('screen')
  assert.equal(hash(await pixels()),edited)
  await tap('undo')
  assert.equal(hash(await pixels()),original)
  await tap('redo')
  assert.equal(hash(await pixels()),edited)
  for(const [width,height] of (mobile?[[390,844],[844,390],[320,568],[568,320]]:[[1440,900],[760,590]])){
    await p.setViewportSize({width,height})
    await by('observedPick').scrollIntoViewIfNeeded()
    const fit=await by('observedPick').evaluate(el=>{
      const r=el.getBoundingClientRect()
      const owner=y=>el.contains(document.elementFromPoint(r.left+r.width/2,y))
      return owner(r.top+2)&&owner(r.bottom-2)&&r.width>=44&&r.height>=44&&r.left>=0&&r.right<=innerWidth+1&&el.scrollWidth<=el.clientWidth+1
    })
    await p.screenshot({path:join(shots,width+'x'+height+'.png')})
    assert.ok(fit,JSON.stringify([width,height]))
  }
  await tap('planeForget')
  await by('planeOptions').waitFor({state:'hidden'})
  assert.equal(await by('observedResult').textContent(),'')
  assert.deepEqual(errors,[])
  assert.deepEqual(external,[])
  console.log(mobile?'WebKit':'Chrome',count,'independent reports, refusal, retry, checksum, photo, focus, layout passed')
}

withSite(async base=>{
  await setup()
  await worker()
  for(const mobile of [false,true]){
    const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
    const p=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1440,height:900},isMobile:mobile,hasTouch:mobile})
    try { await editor(p,base,mobile) }
    catch (e) { console.error('Editor status',await p.locator('#status').textContent({timeout:1500}).catch(()=>''));throw e }
    finally { await browser.close() }
  }
}).catch(e=>{console.error(e);process.exitCode=1})
