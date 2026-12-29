// Run against generated public assets and the public observation manifests.
// Browser and CLI must independently reopen and publish the same linear data.
const {chromium,webkit}=require('playwright')
const {createHash}=require('node:crypto')
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const os=require('node:os')
const path=require('node:path')
const {execFileSync}=require('node:child_process')
const withSite=require('./site.cjs')
const [which,root,binary,expected,engine='chrome',kind='desktop',align='off',reportPath]=process.argv.slice(2)
assert.ok(['ls-her','holomon','whirlpool','weighted','sutherland','detector','ngc896','helix'].includes(which))
const weighted=which==='weighted',method=weighted?'weighted':'mean'
const rgb=which==='whirlpool',hol=which==='holomon'
const helix=which==='helix'
const nebula=which==='ngc896'||helix
const grouping=helix?'date':'night'
const registered=align===(hol||nebula?'similarity':'shift')
if(nebula)assert.ok(registered)
assert.ok(registered||(!rgb&&align==='off'))
const large=which==='detector'
const south=which==='sutherland'||large||nebula?require(path.resolve(reportPath)):null
if(helix)assert.equal(south.grouping,grouping)
const mixed=which==='sutherland'&&south.detectors===210
if(mixed){
  assert.equal(south.rows.length,210)
  assert.equal(south.rows.filter(r=>r[3]).length,95)
  assert.equal(south.sha256,'884b1029dda12160856fb3c3b92ab7f3800877fb5894a49a9c273560fb7a3326')
}
const fullNight=large&&south.field
const stageLimit=fullNight?1500000:60000
const counts=south?new RegExp(south.rows.filter(r=>r[3]).length+' of '+south.rows.length):weighted?/115 of 115/:hol?(registered?/367 of 420/:/368 of 420/):rgb?/41 of 43/:/52 of 52/
const her=which==='ls-her'
function aroundMidnight(){
  const all=require('../tracking/holomon.json')
  const lights=all.filter(r=>r[2]==='Light Frame'&&r[5]===60).sort((a,b)=>a[3].localeCompare(b[3]))
  const at=lights.findIndex(r=>r[3].startsWith('2017-10-13'))
  const masters=['Bias Frame','Dark Frame','Flat Field'].flatMap(role=>all.filter(r=>r[2]===role))
  const list=[...lights.slice(at-50,at+50),...masters]
  assert.equal(list.length,115)
  assert.equal(list[17][0],'hatp16b-281.fit')
  return list
}
const rows=south?south.rows:weighted?aroundMidnight():her ? require('../tracking/ls-her.json').filter(r=>r.split!=='control')
  .map(r=>[r.id+'.fits.fz',r.sha256,r.role]) : require('../tracking/'+which+'.json')
const files=rows.map(([name])=>path.resolve(root,name))
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const cli=path.resolve(binary)
const mobile=kind==='phone'
const portrait={width:390,height:844},landscape={width:844,height:390}
const viewport=mobile?portrait:{width:1440,height:910}
const referenceHashes={
  'ls-her':'4bfabacdf34dc94ddfe2edc489d861820202c19e5dadcfe5ed26766f36527f72',
  'whirlpool':'cafcc8027dfba06663726010511f06820753a8072f57f453fa5d9e0c7b445db9',
  'holomon':'d84d3870b1cef1672c4a8f951f79e8e94aadb9a70b8ee13c80b51392986db39e'
}
const sha=south?south.sha256:weighted?'f4d8a52d0cb8d994220eaba30a182b029eae8f23e6df1bfef3f83078847e3289':registered?referenceHashes[which]:her?'34ce7ab0fe0e1288fa4a5e2717181f4603a5f10d662e923ff6f277af23043281':
  '22a8a618cd06bfc00457d3cca6765e8d6a43977095431607d0b9c3ea7e7b66bf'

async function trial(base,page,dir){
  page.setDefaultTimeout(20000)
  const id=name=>page.locator('#'+name)
  const row=name=>page.locator('[id^='+name+'-]')
  const press=el=>mobile ? el.tap() : el.click()
  const click=name=>press(id(name))
  const ready=async()=>{
    await id('cancel').waitFor({state:'hidden',timeout:fullNight?1500000:240000})
    await id('preview').waitFor()
  }
  const download=async key=>{
    const [item]=await Promise.all([page.waitForEvent('download',{timeout:150000}),click(key)])
    return fs.readFile(await item.path())
  }
  const add=async items=>{
    const start=performance.now()
    await click('stack')
    await id('multi').setInputFiles(items,{timeout:90000})
    assert.equal(await row('pickframe').count(),items.length)
    await ready()
    const invalid=await row('desc').evaluateAll(nodes=>nodes.filter(x=>/Pending|Problem/.test(x.textContent)).length)
    assert.equal(invalid,0)
    console.log(which,engine,kind,'reviewed',items.length,Math.round(performance.now()-start),'ms')
  }
  const failures=[]
  const origin=new URL(base).origin
  page.on('pageerror',err=>failures.push(err.message))
  page.on('request',req=>{
    if(req.method()!=='GET'||(!req.url().startsWith('blob:')&&new URL(req.url()).origin!==origin)) failures.push('unexpected request')
  })
  await page.goto(base+'/app/')
  await add(files)
  assert.doesNotMatch(await id('stackError').textContent(),/No alignment/)
  const reference=large||nebula?rows.findIndex(r=>r[2]==='L'&&r[3]):south?7:weighted?17:her?1:rgb?0:rows.findIndex(r=>r[2]==='Light Frame'&&r[5]===60)
  assert.ok(reference>=0)
  const selected=reference+1
  await press(row('pin').nth(reference))
  await press(row('pickframe').nth(selected))
  await ready()
  if(!mobile){
    const latencies=[]
    for(let i=0;i<20;i++){
      const to=i%2===0 ? selected+1 : selected
      const start=performance.now()
      await page.keyboard.press(i%2===0 ? 'ArrowDown' : 'ArrowUp')
      assert.equal(await id('frameName').textContent(),rows[to][0])
      latencies.push(performance.now()-start)
    }
    const p95=latencies.sort((x,y)=>x-y)[18]
    console.log('20 arrow keys p95',p95.toFixed(2),'ms, max',latencies[19].toFixed(2),'ms')
    assert.ok(p95<=100)
    await ready()
  }
  if(await id('zoomMenu').isVisible())await click('zoomMenu')
  await click('plus')
  if(await id('zoomDone').isVisible())await click('zoomDone')
  if(hol){
    const remove=rows.flatMap((r,i)=>r[2]==='Light Frame'&&r[5]!==60?[i]:[])
    assert.equal(remove.length,52)
    await click('workspace-1')
    assert.match(await id('duration').textContent(),/60(\.0)? s lights/)
    const apply=async()=>{
      if(mobile) await click('duration')
      else {
        await id('duration').press('Enter')
        assert.equal(await page.evaluate(()=>document.activeElement.id),'duration')
      }
    }
    await apply()
    assert.match(await id('groupResult').textContent(),/353 lights/)
    const flags=async()=>row('include').evaluateAll(nodes=>nodes.map(el=>el.checked))
    assert.deepEqual(await flags(),rows.map((_,i)=>!remove.includes(i)))
    await click('undoMatch')
    assert.ok((await flags()).every(Boolean))
    assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
    await apply()
    assert.deepEqual(await flags(),rows.map((_,i)=>!remove.includes(i)))
    console.log('Duration cut, undo, repeat and 420 flags matched')

  }
  await click('workspace-2')
  await id('align').selectOption(align)
  await id('method').selectOption(method)
  if(weighted){
    const capture=async suffix=>{
      if(process.env.NIGHT_RENDER) await page.screenshot({path:process.env.NIGHT_RENDER+'-'+suffix+'.png'})
    }
    assert.equal(await id('stackSummary').getAttribute('aria-label'),'Change stack settings, No alignment, Noise weighted')
    const summaryFits=()=>id('stackSummary').evaluate(el=>[el,...el.children].every(
      x=>x.scrollWidth<=x.clientWidth+1&&x.scrollHeight<=x.clientHeight+1))
    assert.ok(await summaryFits())
    await capture('settings')
    await click('workspace-0')
    await row('pickframe').nth(selected).scrollIntoViewIfNeeded()
    await capture('list')
    if(mobile){
      await page.setViewportSize(landscape)
      await row('pickframe').nth(selected).scrollIntoViewIfNeeded()
      assert.ok(await summaryFits())
      await capture('landscape')
      for(const size of [{width:320,height:568},{width:568,height:272}]){
        await page.setViewportSize(size)
        await row('pickframe').nth(selected).scrollIntoViewIfNeeded()
        assert.ok(await summaryFits())
        assert.ok((await id('reviewBody').boundingBox()).height>=60)
        await capture(String(size.width))
      }
      await page.setViewportSize(portrait)
    }
    assert.equal(await id('reference').textContent(),'Pinned reference · '+rows[reference][0])
    assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
    assert.ok(await row('pin').nth(reference).isVisible())
    await click('workspace-2')
    assert.ok(await id('alignmentReport').isHidden())
    assert.ok(await id('showResiduals').isHidden())
  }
  await id('groupByDate').selectOption(rgb?'all':grouping)
  if(rgb){
    const flags=async()=>row('include').evaluateAll(nodes=>nodes.map(el=>el.checked))
    const startFrame=await id('frameName').textContent()
    const width=()=>id('preview').evaluate(el=>el.getBoundingClientRect().width)
    const zoom=await width()
    for(const n of [43,42]){
      const issue=async()=>{
        assert.match(await id('stackError').textContent(),new RegExp('Frame '+n+' .*ISOSPEED'))
        assert.ok(await id('integrate').isDisabled())
        assert.ok(await id('calibratedReport').isDisabled())
        if(await id('frameName').textContent()===rows[n-1][0]) {
          assert.ok(await id('inspectFailure').isHidden())
        } else {
          assert.ok(await id('inspectFailure').isVisible())
          assert.equal(await id('inspectFailure').textContent(),'Review frame '+n)
        }
        assert.deepEqual(await flags(),rows.map((_,i)=>i<n))
        assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
      }
      await issue()
      if(mobile)await click('inspectFailure')
      else await id('inspectFailure').press('Enter')
      await ready()
      assert.equal(await id('frameName').textContent(),rows[n-1][0])
      assert.match(await id('groupLabel').textContent(),n===43?/ISO 23\b/:/ISO 200\b/)
      assert.match(await id('stackError').textContent(),n===43?/ISO 23 differs from 500/:/ISO 200 differs from 500/)
      assert.ok(Math.abs((await width())-zoom)<1)
      await click('includeCurrent')
      await click('undoChoice')
      await issue()
      await click('includeCurrent')
      await press(row('pickframe').nth(selected))
      await ready()
      assert.equal(await id('frameName').textContent(),startFrame)
      await click('workspace-2')
    }
    assert.deepEqual(await flags(),rows.map(r=>r[2]==='L'))
    assert.ok(await id('calibratedReport').isHidden())
    assert.ok(Math.abs((await width())-zoom)<1)
    console.log('Inspected both ISO conflicts, excluded, undid and retried with all 41 lights')
  }
  if(south) {
    assert.ok(await id('integrate').isDisabled())
    await click('workspace-1')
    if(!large&&!nebula)assert.match(await id('groupLabel').textContent(),/5 reads/)
    if(nebula)assert.match(await id('groupLabel').textContent(),helix?/NGC7293/i:/NGC 896/i)
    const flags=async()=>row('include').evaluateAll(nodes=>nodes.map(el=>el.checked))
    await click('groupOnly')
    assert.deepEqual(await flags(),rows.map(row=>row[3]))
    await click('undoMatch')
    assert.ok((await flags()).every(Boolean))
    assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
    await click('groupOnly')
    assert.deepEqual(await flags(),rows.map(row=>row[3]))
    await click('workspace-2')
    assert.equal(await id('groupByDate').inputValue(),grouping)
    console.log('Detector roster, match, undo and repeat passed')
    if((nebula||mixed)&&process.env.NIGHT_RENDER){
      if(mobile)await page.setViewportSize(landscape)
      await page.screenshot({path:process.env.NIGHT_RENDER+'-setup.png'})
      if(mobile)await page.setViewportSize(portrait)
    }
    if(large){
      assert.ok(!await id('trimSection').isChecked())
      const original=await id('frameName').textContent()
      await click('integrate')
      await ready()
      assert.match(await id('stackError').textContent(),/flat/i)
      assert.equal(await id('frameName').textContent(),original)
      assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
      await click('trimSection')
      const left=id('margin-0')
      await left.fill('32767')
      await left.blur()
      assert.ok(await id('integrate').isDisabled())
      assert.match(await id('stackError').textContent(),/Reduce the margins/)
      await left.fill('24')
      await left.blur()
      assert.match(await id('status').textContent(),/Trim changed/)
      const inspect=async()=>{
        assert.equal(await id('trimResult').textContent(),'Output · '+south.shape.join(' × ')+' pixels')
        assert.deepEqual(await flags(),rows.map(row=>row[3]))
        await id('trimResult').scrollIntoViewIfNeeded()
        if(page.viewportSize().height>=590)await page.locator('.marginGrid').evaluate(el=>el.scrollIntoView({block:'center'}))
        if(process.env.NIGHT_RENDER)await page.screenshot({path:process.env.NIGHT_RENDER+'-'+page.viewportSize().width+'.png'})
      }
      await inspect()
      if(mobile){
        await page.setViewportSize(landscape)
        await inspect()
        await page.setViewportSize(portrait)
      }
      console.log('Recovered from bad flat, invalid margin and shape check')
    }
  }
  if(weighted) {
    assert.ok(await id('integrate').isDisabled())
    assert.ok(await id('stackError').textContent())
    await id('groupByDate').selectOption('all')
  }
  if(hol){
    assert.ok(await id('integrate').isDisabled())
    assert.ok(await id('stackError').textContent())
    await id('groupByDate').selectOption('all')
    if(registered){
      const lost=rows.findIndex(r=>r[0]==='hatp16b-275.fit')
      assert.ok(lost>0)
      const before=await id('frameName').textContent()
      const zoom=await id('preview').evaluate(el=>el.getBoundingClientRect().width)
      await click('integrate')
      await ready()
      assert.match(await id('stackError').textContent(),/hatp16b-275\.fit.*star signal/)
      assert.equal(await id('frameName').textContent(),before)
      assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
      assert.match(await id('stackCount').textContent(),/368 of 420/)
      assert.equal(await id('inspectFailure').textContent(),'Review frame '+(lost+1))
      await click('inspectFailure')
      await ready()
      assert.ok(await id('inspectFailure').isHidden())
      assert.equal(await id('frameName').textContent(),rows[lost][0])
      assert.ok(Math.abs((await id('preview').evaluate(el=>el.getBoundingClientRect().width))-zoom)<1)
      if(mobile)await click('includeCurrent')
      else await row('pickframe').nth(lost).press('Space')
      assert.match(await id('stackCount').textContent(),counts)
      await click('undoChoice')
      assert.ok(await row('include').nth(lost).isChecked())
      await click('includeCurrent')
      assert.ok(!(await row('include').nth(lost).isChecked()))
      await press(row('pickframe').nth(selected))
      await ready()
      assert.equal(await id('frameName').textContent(),before)
      assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
      console.log('Recovered from failed light',lost+1,'after inspection, explicit exclusion, undo and repeat')
    }
  }
  assert.equal(await id('stackError').textContent(),'')
  assert.match(await id('stackCount').textContent(),counts)
  await click('workspace-0')
  await press(page.locator('summary').filter({hasText:'Session'}))
  const session=await download('saveList')
  const saved=JSON.parse(session)
  assert.deepEqual(saved[0].slice(0,5),[large?'Blood Moon 4':'Blood Moon 3',align,method,String(selected),String(reference)])
  assert.equal(saved[4].length,rows.length)
  if(south)assert.equal(saved[0][5],'median:median:median:'+grouping)
  if(large)assert.deepEqual(saved[5],['trimsec','24,0,0,0'])
  const list=path.join(dir,'list.bmoon')
  await fs.writeFile(list,session,{flag:'wx'})
  if((large||nebula||mixed)&&process.env.NIGHT_RENDER)await fs.writeFile(process.env.NIGHT_RENDER+'.bmoon',session,{flag:'wx'})
  console.log('Saved',session.length,'bytes, verifying CLI with reversed file order')
  execFileSync(cli,['session','stack',list,'cli.fit',...files.toReversed()],{cwd:dir,timeout:fullNight?1500000:150000})
  assert.equal(hash(await fs.readFile(path.join(dir,'cli.fit'))),sha)
  const frame=await id('frameName').textContent()
  const scale=await id('preview').evaluate(el=>el.getBoundingClientRect().width)
  if(mobile){
    await page.setViewportSize(landscape)
    assert.equal(await id('frameName').textContent(),frame)
    await page.setViewportSize(portrait)
  }
  await page.reload()
  await add(files.toReversed())
  await id('manifest').setInputFiles(list)
  await page.waitForFunction(value=>document.getElementById('frameName').textContent===value,frame,{timeout:fullNight?1500000:60000})
  await ready()
  assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
  assert.ok(Math.abs((await id('preview').evaluate(el=>el.getBoundingClientRect().width))-scale)<1)
  await click('workspace-2')
  assert.equal(await id('stackError').textContent(),'')
  if(registered) {
    const report=await download('alignmentReport')
    if(nebula)assert.equal(hash(report),south.raw)
    else assert.ok(report.equals(await fs.readFile(reportPath)))
    console.log('Exact report',report.length,'bytes')
    if(hol){
      await click('calibratedReport')
      await page.waitForFunction(()=>/Registering · [2-9]/.test(document.getElementById('status').textContent),null,{timeout:60000})
      const start=performance.now()
      await click('cancel')
      await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
      const latency=performance.now()-start
      console.log('Calibrated report cancel',latency.toFixed(2),'ms')
      assert.ok(latency<=500)
      assert.equal(await id('frameName').textContent(),frame)
      assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
    }
    if(rgb) {
      assert.ok(await id('calibratedReport').isHidden())
      assert.deepEqual(await row('include').evaluateAll(nodes=>nodes.map(el=>el.checked)),rows.map(r=>r[2]==='L'))
      assert.ok(report.equals(await fs.readFile(expected.replace(/\.fit$/,'.csv'))))
    } else {
      const calibrated=await download('calibratedReport')
      assert.ok(calibrated.equals(await fs.readFile(expected.replace(/\.fit$/,'.csv'))))
      assert.ok(!calibrated.equals(report))
      if(nebula)assert.equal(hash(calibrated),south.calibrated)
      assert.match(await id('status').textContent(),/· calibrated lights/)
      console.log('Exact calibrated report',calibrated.length,'bytes')
    }
  }
  if(weighted||south){
    assert.equal(await id('method').inputValue(),method)
    if(weighted)assert.equal(await id('reference').textContent(),'Pinned reference · '+rows[reference][0])
    if(south) {
      if(large) {
        assert.ok(await id('trimSection').isChecked())
        assert.equal(await id('margin-0').inputValue(),'24')
        assert.equal(await id('trimResult').textContent(),'Output · '+south.shape.join(' × ')+' pixels')
      }
      assert.equal(await id('groupByDate').inputValue(),grouping)
      assert.deepEqual(await row('include').evaluateAll(nodes=>nodes.map(el=>el.checked)),rows.map(row=>row[3]))
    }
    const phases=weighted?['Measuring flats','Measuring sky noise']:
      nebula?['Measuring flats','Building masters','Stacking']:['Measuring flats']
    for(const phase of phases){
      await click('integrate')
      await page.waitForFunction(phase=>document.getElementById('status').textContent.startsWith(phase),phase,{timeout:stageLimit})
      const start=performance.now()
      await click('cancel')
      await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
      const latency=performance.now()-start
      console.log(phase,'cancel',latency.toFixed(2),'ms')
      assert.ok(latency<=500)
      assert.equal(await id('frameName').textContent(),frame)
      assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
      assert.ok(Math.abs((await id('preview').evaluate(el=>el.getBoundingClientRect().width))-scale)<1)
      assert.match(await id('stackCount').textContent(),counts)
    }
  }
  await click('integrate')
  await page.waitForFunction(aligned=>(aligned?/Registering · [2-9]/:/Stacking · [1-9]/)
    .test(document.getElementById('status').textContent),registered,{timeout:stageLimit})
  const stop=performance.now()
  await click('cancel')
  await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
  const elapsed=performance.now()-stop
  console.log(registered?'Registering':'Stacking','cancel',elapsed.toFixed(2),'ms')
  assert.ok(elapsed<=500)
  assert.equal(await id('frameName').textContent(),frame)
  assert.equal(await row('pin').nth(reference).getAttribute('aria-pressed'),'true')
  assert.match(await id('stackCount').textContent(),counts)
  if(nebula||mixed){
    assert.deepEqual(await row('include').evaluateAll(nodes=>nodes.map(el=>el.checked)),rows.map(row=>row[3]))
    assert.ok(Math.abs((await id('preview').evaluate(el=>el.getBoundingClientRect().width))-scale)<1)
  }
  const start=performance.now()
  await click('integrate')
  await id('saveMaster').waitFor({timeout:fullNight?1500000:180000})
  console.log('Retry',((performance.now()-start)/1000).toFixed(3),'s')
  await click('saveMaster')
  const master=await download('download')
  assert.equal(hash(master),sha)
  assert.ok(master.equals(await fs.readFile(expected)))
  const out=path.join(dir,'download.fits')
  await fs.writeFile(out,master,{flag:'wx'})
  execFileSync(cli,['info',out],{cwd:dir,timeout:45000})
  await page.reload()
  await id('pick').setInputFiles(out)
  await page.waitForFunction(()=>!document.getElementById('cancel').offsetHeight && document.body.textContent.includes('download.fits'))
  if(rgb)assert.match(await id('dimensions').textContent(),/RGB/)
  assert.deepEqual(failures,[])
  if(weighted||south||rgb) for(const [i,file] of files.entries()) assert.equal(hash(await fs.readFile(file)),rows[i][1])
  console.log('Fresh reopen, exact FITS',sha)
}

withSite(async base=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'night-web-'))
  let browser,page
  try {
    assert.equal(hash(await fs.readFile(expected)),sha)
    for(const [i,file] of files.entries()) assert.equal(hash(await fs.readFile(file)),rows[i][1])
    browser=await (engine==='chrome'?chromium.launch({channel:'chrome'}):webkit.launch())
    page=await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
    console.log(engine,browser.version(),kind)
    await trial(base,page,dir)
  } catch(e) {
    if(page&&!page.isClosed()) console.error(await page.evaluate(()=>['status','frameState','stackCount','stackError'].map(k=>document.getElementById(k)?.textContent)).catch(()=>[]))
    throw e
  } finally {
    await browser?.close()
    await fs.rm(dir,{recursive:true,force:true})
  }
}).catch(e=>{console.error(e.message.slice(0,450),e.stack.split('\n').filter(l=>l.includes('night_browser')).slice(0,2));process.exitCode=1})
