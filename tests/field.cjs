// Use the development SCI arrays prepared by tests/field.py or tests/star_field.py.
const assert=require('node:assert/strict')
const {execFileSync}=require('node:child_process')
const {createHash}=require('node:crypto')
const fs=require('node:fs/promises')
const os=require('node:os')
const path=require('node:path')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const mode=process.argv[4]||'field'
// The long variants replay public lights under distinct names. Do not
// treat the repeated pixels as additional scientific observations.
const deep=/^joint-(median|sigma|trim|max|rejection)$/.test(mode)
const reducer=deep?mode.slice(6):'mean'
assert.ok(deep||['field','star-field','missing-sky','joint-field','joint-before'].includes(mode))
const joint=mode.startsWith('joint-')
const method=deep?'joint-field':mode==='missing-sky'?'field':mode==='joint-before'?'star-field':mode
const compareReport=(rows,expected)=>{
  assert.deepEqual(rows.slice(0,2),expected.slice(0,2))
  assert.equal(rows.length,expected.length)
  const columns=joint?30:20
  const prefix=joint?7:5
  for(let k=2;k<rows.length;k++){
    const actual=rows[k].split(','),target=expected[k].split(',')
    assert.deepEqual(actual.slice(0,prefix),target.slice(0,prefix))
    assert.equal(actual.length,columns)
    for(let i=prefix;i<columns;i++)assert.ok(Math.abs(+actual[i]-target[i])<1e-8)
  }
}
const captures=process.argv[5]
const dark=process.argv[6]
const hash=data=>createHash('sha256').update(data).digest('hex')

async function test(page,base,mobile,files,expected,cli,dir) {
  const by=id=>page.locator('#'+id)
  const press=el=>mobile ? el.tap() : el.click()
  const click=id=>press(by(id))
  const row=key=>page.locator('[id^="'+key+'-"]')
  const download=async key=>{
    const [item]=await Promise.all([page.waitForEvent('download'),click(key)])
    return fs.readFile(await item.path())
  }
  const ready=async()=>{
    await by('cancel').waitFor({state:'hidden'})
    assert.equal(await by('stackError').textContent(),'')
  }
  const capture=async label=>{
    if(!captures)return
    const original=page.viewportSize()
    const sizes=mobile?[[390,844],[320,568],[844,390],[568,272]]:[[1440,900],[760,590]]
    for(const [width,height] of sizes) {
      await page.setViewportSize({width,height})
      await page.evaluate(async()=>{
        await document.fonts.ready
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
      })
      const extent=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth])
      assert.ok(extent[0]<=extent[1]+1,extent)
      assert.equal(await by('frameName').textContent(),'source.fit')
      assert.equal(await by('align').inputValue(),method)
      const controls=await page.locator('#align,#method,#showResiduals,#alignmentReport').evaluateAll(nodes=>
        nodes.filter(node=>node.getClientRects().length).map(node=>{
          const {width,height}=node.getBoundingClientRect()
          return [node.id,Math.round(width),Math.round(height)]
        }))
      if(label==='setup')console.log(width,JSON.stringify(controls))
      assert.ok(controls.length>=3)
      if(mode==='star-field'||joint)for(const [id,w,h] of controls) {
        const min=mobile?44:32
        assert.ok(w>=min&&h>=min,`${width} ${id} measured ${w}×${h}`)
      }
      await page.screenshot({path:path.join(captures,label+'-'+width+'.png'),animations:'disabled'})
    }
    await page.setViewportSize(original)
  }
  page.setDefaultTimeout(deep?120000:18000)
  await page.goto(base+'/app/')
  await click('stack')
  await by('multi').setInputFiles(files)
  await page.waitForFunction(n=>Array.from(document.querySelectorAll('[id^=desc-]'))
    .filter(x=>x.textContent.includes('1014')).length===n,files.length)
  await ready()
  await click('workspace-2')
  await by('align').selectOption(method)
  await by('method').selectOption(reducer)
  await ready()
  await click('workspace-0')
  await press(row('pin').first())
  await press(row('pickframe').nth(1))
  await page.waitForFunction(()=>document.getElementById('frameName').textContent==='source.fit')
  await ready()
  if(deep){
    await click('workspace-2')
    assert.equal(await by('method').inputValue(),reducer)
    await click('integrate')
    await page.waitForFunction(()=>/^Stacking · [1-9]/.test(document.getElementById('status').textContent)||
      document.getElementById('stackError').textContent)
    assert.equal(await by('stackError').textContent(),'')
    console.log(reducer,files.length,page.viewportSize().width,'combining')
    const original=page.viewportSize()
    await page.setViewportSize(mobile?{width:844,height:390}:{width:760,height:590})
    const t=performance.now()
    await click('cancel')
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
    const latency=performance.now()-t
    assert.ok(latency<=500,'cancel took '+latency+' ms')
    assert.equal(await by('frameName').textContent(),'source.fit')
    assert.equal(await by('align').inputValue(),method)
    assert.equal(await by('method').inputValue(),reducer)
    assert.equal(await row('pin').first().getAttribute('aria-pressed'),'true')
    assert.equal(await row('pickframe').count(),files.length)
    await page.setViewportSize(original)
    await page.evaluate(()=>{
      // Observe only visible status text and animation frame delivery.
      const clock={updates:[],gaps:[],stop:false}
      window.stackTrial=clock
      let then
      const status=document.getElementById('status')
      function observe(now){
        if(clock.stop)return
        const part=/^Stacking · (\d+)%/.exec(status.textContent)
        if(part){
          if(clock.updates.at(-1)!==+part[1])clock.updates.push(+part[1])
          if(then!==undefined)clock.gaps.push(now-then)
          then=now
        }
        requestAnimationFrame(observe)
      }
      requestAnimationFrame(observe)
    })
    const start=performance.now()
    await click('integrate')
    await by('saveMaster').waitFor()
    const {updates,gaps}=await page.evaluate(()=>{
      window.stackTrial.stop=true
      return window.stackTrial
    })
    const elapsed=performance.now()-start
    assert.ok(updates.length>=3&&updates.every((p,i)=>!i||updates[i-1]<p),JSON.stringify(updates))
    assert.ok(gaps.length>=20)
    const p95=gaps.sort((a,b)=>a-b)[Math.ceil(gaps.length*.95)-1]
    console.log(reducer,files.length,original.width,'cancel ms',latency.toFixed(2),
      'retry ms',elapsed.toFixed(2),'progress updates',updates.length,
      'frame gap p95 and max ms',p95.toFixed(2),gaps.at(-1).toFixed(2))
    assert.ok(p95<=100)
    await saveAndReopen()
    console.log(reducer,files.length,original.width,'retry, export and reopen matched CLI')
    return
  }
  if(mode==='missing-sky'){
    await click('workspace-2')
    await capture('setup')
    await click('showResiduals')
    await page.waitForFunction(()=>document.getElementById('status').textContent.includes('Could not measure residuals'))
    await capture('overlay')
    return
  }
  if(mode==='joint-before'){
    await click('workspace-2')
    await capture('setup')
    await click('showResiduals')
    await page.waitForFunction(()=>document.getElementById('residualHint').textContent.includes('check stars shown'))
    await capture('overlay')
    return
  }
  await press(page.locator('summary').filter({hasText:'Session'}))
  const session=await download('saveList')
  const parsed=JSON.parse(session)
  assert.equal(parsed[0][1],method)
  const list=path.join(dir,'check.bmoon')
  const out=path.join(dir,'list.fit')
  await fs.writeFile(list,session,{flag:'wx'})
  execFileSync(cli,['session','stack',list,out,...files.toReversed()],{cwd:dir})
  assert.equal(hash(await fs.readFile(out)),expected)
  await page.reload()
  await click('stack')
  await by('multi').setInputFiles(files.toReversed())
  await page.waitForFunction(n=>Array.from(document.querySelectorAll('[id^=desc-]')).filter(x=>x.textContent.includes('1014')).length===n,files.length)
  await ready()
  await by('manifest').setInputFiles(list)
  await page.waitForFunction(()=>document.getElementById('frameName').textContent==='source.fit'&&
    document.querySelector('[id^=pin-]').getAttribute('aria-pressed')==='true')
  await ready()
  await click('workspace-2')
  assert.equal(await by('align').inputValue(),method)
  await capture('setup')
  await click('showResiduals')
  await page.waitForFunction(()=>document.getElementById('residualHint').textContent.includes('check stars shown'))
  if(joint)assert.match(await by('residualHint').textContent(),/Pair/)
  assert.equal(await by('residuals').locator('span').count(),60)
  await capture('overlay')
  console.log(page.viewportSize().width,await by('residualHint').textContent())
  const report=String(await download('alignmentReport')).trim().split('\n')
  const native=String(execFileSync(cli,['registration',method,...files])).trim().split('\n')
  compareReport(report,native)
  await by('method').selectOption('drizzle')
  assert.match(await by('stackError').textContent(),/solved fields|star fields/i)
  await by('method').selectOption('mean')
  await ready()
  if(mode==='star-field'||joint){
    await click('integrate')
    await by('cancel').waitFor({state:'visible'})
    const start=performance.now()
    await click('cancel')
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
    const elapsed=performance.now()-start
    console.log('Cancel',elapsed.toFixed(2),'ms')
    assert.ok(elapsed<=500)
    assert.equal(await by('frameName').textContent(),'source.fit')
    assert.equal(await by('align').inputValue(),method)
    assert.equal(await row('pin').first().getAttribute('aria-pressed'),'true')
  }
  await click('integrate')
  await saveAndReopen()
  async function saveAndReopen(){
    await click('saveMaster')
    await by('filename').fill('field-map')
    const master=await download('download')
    assert.equal(hash(master),expected)
    await page.reload()
    const [picker]=await Promise.all([page.waitForEvent('filechooser'),click('open')])
    await picker.setFiles({name:'reopen.fits',mimeType:'application/fits',buffer:master})
    await page.waitForFunction(()=>document.getElementById('title').textContent==='reopen.fits')
    await by('cancel').waitFor({state:'hidden'})
    await click('export')
    await by('source').selectOption('original')
    assert.equal(hash(await download('download')),expected)
  }
  console.log(page.viewportSize().width,'report, session, mean and reopen matched CLI')

  // Registration failure must identify the right file without silently
  // changing the review. Exercise keyboard and touch recovery separately.
  if(mode==='star-field'||joint){
    const blank=await fs.readFile(files[1])
    // star_field.py creates a fresh, one-block header and a single SCI array.
    assert.match(blank.subarray(0,2880).toString('ascii'),/END {77}/)
    blank.fill(0,2880)
    const bad=path.join(dir,'empty.fit')
    await fs.writeFile(bad,blank,{flag:'wx'})
    await page.reload()
    await click('stack')
    await by('multi').setInputFiles([...files,bad])
    await page.waitForFunction(n=>Array.from(document.querySelectorAll('[id^=desc-]'))
      .filter(el=>el.textContent.includes('1014')).length===n,files.length+1)
    await ready()
    await press(row('pin').first())
    await press(row('pickframe').nth(1))
    await ready()
    if(await by('zoomMenu').isVisible())await click('zoomMenu')
    await click('plus')
    if(await by('zoomDone').isVisible())await click('zoomDone')
    const zoom=await by('preview').evaluate(el=>el.getBoundingClientRect().width)
    await click('workspace-2')
    await by('align').selectOption(method)
    await by('method').selectOption('mean')
    await click('integrate')
    await by('inspectFailure').waitFor()
    assert.match(await by('stackError').textContent(),/empty\.fit.*32 shared stars/)
    assert.equal(await by('frameName').textContent(),'source.fit')
    assert.ok(await row('include').nth(files.length).isChecked())
    assert.equal(await row('pin').first().getAttribute('aria-pressed'),'true')
    assert.equal(await by('inspectFailure').textContent(),'Review frame '+(files.length+1))
    if(mobile)await click('inspectFailure')
    else await by('inspectFailure').press('Enter')
    await ready()
    assert.equal(await by('frameName').textContent(),'empty.fit')
    assert.ok(Math.abs((await by('preview').evaluate(el=>el.getBoundingClientRect().width))-zoom)<1)
    await click('workspace-2')
    await click('showResiduals')
    await page.waitForFunction(()=>document.getElementById('residualHint').textContent.includes('32 shared stars'))
    await click('includeCurrent')
    await ready()
    assert.ok(!await row('include').nth(files.length).isChecked())
    await click('workspace-0')
    await click('undoChoice')
    await ready()
    assert.ok(await row('include').nth(files.length).isChecked())
    await click('includeCurrent')
    await ready()
    assert.ok(!await row('include').nth(files.length).isChecked())
    await click('workspace-2')
    assert.equal(await by('align').inputValue(),method)
    await click('integrate')
    await click('saveMaster')
    assert.equal(hash(await download('download')),expected)
    assert.equal(hash(await fs.readFile(bad)),hash(blank))
    console.log('Identified blank final light. Exclusion, undo, zoom, reference and retry passed.')
    if(!dark)return
    const originalDark=hash(await fs.readFile(dark))
    const result=path.join(dir,'calibrated.fit')
    execFileSync(cli,['calibrate','L'.repeat(files.length)+'D','mean',result,'--'+method,...files,dark])
    const corrected=hash(await fs.readFile(result))
    assert.notEqual(expected,corrected)
    await page.reload()
    await click('stack')
    await by('multi').setInputFiles([...files,dark])
    await page.waitForFunction(n=>Array.from(document.querySelectorAll('[id^=desc-]'))
      .filter(el=>el.textContent.includes('1014')).length===n,files.length+1)
    await ready()
    await press(row('pin').first())
    await press(row('pickframe').nth(files.length))
    await ready()
    await by('role').selectOption('D')
    await press(row('pickframe').nth(1))
    await ready()
    await click('workspace-2')
    await by('align').selectOption(method)
    await by('method').selectOption('mean')
    const table=String(await download('calibratedReport')).trim().split('\n')
    const golden=String(execFileSync(cli,['registration',method,'--roles='+'L'.repeat(files.length)+'D',...files,dark])).trim().split('\n')
    assert.notDeepEqual(golden,native)
    compareReport(table,golden)
    await click('integrate')
    await click('saveMaster')
    assert.equal(hash(await download('download')),corrected)
    assert.equal(hash(await fs.readFile(dark)),originalDark)
    console.log('Calibrated report and mean matched CLI')
  }
}

withSite(async base=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'field-stack-'))
  const cli=path.resolve(process.argv[3])
  try {
    const files=[]
    const inputs=[['ibcj01ttq','ref.fit'],['ibcj04jdq','source.fit']]
    if(joint)for(const id of ['ibcj01u9q','ibcj04jtq','ibcj07e0q','ibcj07elq'])inputs.push([id,id+'.fit'])
    for(const [id,name] of inputs) {
      const file=path.join(dir,name)
      await fs.copyFile(path.join(process.argv[2],mode==='field'?'development':'',id,'input.fit'),file)
      files.push(file)
    }
    if(deep)for(let i=files.length;i<60;i++){
      const target=path.join(dir,'repeat-'+i+'.fit')
      await fs.link(files[i%6],target)
      files.push(target)
    }
    const result=path.join(dir,reducer+'.fit')
    const originals=await Promise.all(files.map(async file=>hash(await fs.readFile(file))))
    if(mode!=='missing-sky'&&mode!=='joint-before')execFileSync(cli,['stack',reducer,result,'--'+method,...files])
    const expected=mode==='missing-sky'||mode==='joint-before'?null:hash(await fs.readFile(result))
    if(captures)await fs.mkdir(captures)
    for(const mobile of [false,true]) {
      const tmp=path.join(dir,mobile?'phone':'desktop')
      await fs.mkdir(tmp)
      const browser=mobile ? await webkit.launch() : await chromium.launch({channel:'chrome'})
      try {
        const viewport=mobile?{width:390,height:844}:{width:1440,height:900}
        const page=await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
        const requests=[]
        page.on('request',req=>{
          if(req.method()!=='GET'||(!req.url().startsWith('blob:')&&new URL(req.url()).origin!==new URL(base).origin))
            requests.push('unexpected request')
        })
        page.on('pageerror',()=>requests.push('page error'))
        try { await test(page,base,mobile,files,expected,cli,tmp) }
        catch(e){
          console.error(await page.evaluate(()=>['status','stackError','stackCount'].map(id=>document.getElementById(id)?.textContent)).catch(()=>[]))
          throw e
        }
        assert.deepEqual(requests,[])
        assert.deepEqual(await Promise.all(files.map(async file=>hash(await fs.readFile(file)))),originals)
      } finally { await browser.close() }
    }
  } finally { await fs.rm(dir,{recursive:true,force:true}) }
}).catch(e=>{console.error(e);process.exitCode=1})
