// Run on a fresh output directory with fixtures from tests/timed.py --keep.
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const path=require('node:path')
const {execFileSync}=require('node:child_process')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')

const [binary,root,output,mode]=process.argv.slice(2)
const cli=path.resolve(binary)
const inputs=[0,1,2,3].map(i=>path.resolve(root,'light'+i+'.fit'))
const before=mode==='before'

async function scenario(page,base,mobile){
  const id=k=>page.locator('#'+k)
  const row=k=>page.locator('[id^='+k+'-]')
  const press=el=>mobile?el.tap():el.click()
  const tap=k=>press(id(k))
  const errors=[]
  const origin=new URL(base).origin
  page.on('pageerror',e=>errors.push(e.message))
  page.on('request',req=>{
    if(req.method()!=='GET'||(!req.url().startsWith('blob:')&&new URL(req.url()).origin!==origin))errors.push('unexpected request')
  })
  const folder=path.resolve(output,mobile?'phone':'desktop')
  await fs.mkdir(folder)
  const ready=async()=>{
    await page.waitForFunction(()=>document.querySelectorAll('[id^=desc-]').length===4&&
      [...document.querySelectorAll('[id^=desc-]')].every(e=>!(/Problem|Pending/.test(e.textContent)))&&
      document.getElementById('cancel').hidden)
    await id('preview').waitFor()
  }
  const download=async k=>{
    const [item]=await Promise.all([page.waitForEvent('download'),tap(k)])
    return fs.readFile(await item.path())
  }
  const add=async files=>{
    await tap('stack')
    await id('multi').setInputFiles(files)
    await ready()
  }
  const fill=async(k,v)=>{
    await id(k).fill(v)
    await id(k).press('Tab')
  }
  await page.goto(base+'/app/')
  await add(inputs)
  await tap('workspace-2')
  await id('align').selectOption('track')
  await id('method').selectOption('mean')
  await fill('motion','10,-5')
  if(!before){
    await id('motionUnit').selectOption('utc')
    assert.equal(await id('motion').inputValue(),'0,0')
    await fill('motion','12,-6')
    await id('motionUnit').selectOption('light')
    assert.equal(await id('motion').inputValue(),'10,-5')
    await id('motionUnit').selectOption('utc')
    assert.equal(await id('motion').inputValue(),'12,-6')
  }else await fill('motion','12,-6')
  await fill('startTarget','35,70')
  await id('prediction').waitFor()
  const layouts=mobile?[[390,844],[844,390],[320,568],[568,320]]:[[1170,800],[760,590]]
  for(const [width,height] of layouts){
    await page.setViewportSize({width,height})
    const ids=before?['motion','startTarget']:['motionUnit','motion','startTarget']
    for(const key of ids){
      await id(key).scrollIntoViewIfNeeded()
      const fit=await id(key).evaluate(e=>{
        const r=e.getBoundingClientRect()
        return [r.left>=0 && r.right<=innerWidth+1,r.height,document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)===e]
      })
      assert.ok(fit[0]&&fit[1]>=30&&fit[2],JSON.stringify({width,height,key,fit}))
    }
    await id(before?'motion':'motionUnit').scrollIntoViewIfNeeded()
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
    await page.screenshot({path:path.join(folder,'setup-'+width+'.png')})
    if(!before){
      await id('settingsHint').evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}))
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
      await page.screenshot({path:path.join(folder,'report-'+width+'.png')})
      if(mode==='pre-report')continue
      const btn=id('alignmentReport')
      await btn.scrollIntoViewIfNeeded()
      assert.equal(await btn.textContent(),'Motion report · CSV')
      assert.equal(await id('showResiduals').isVisible(),false)
      assert.ok(await btn.evaluate(e=>{
        const r=e.getBoundingClientRect()
        return r.left>=0&&r.right<=innerWidth+1&&r.height>=30&&
          document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)===e
      }),JSON.stringify({width,height}))
    }
  }
  if(before||mode==='pre-report')return
  await page.setViewportSize({width:layouts[0][0],height:layouts[0][1]})
  const mark=async(x,y)=>{
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
    const box=await id('preview').boundingBox()
    const pos={x:(x+0.5)*box.width/128,y:(y+0.5)*box.height/112}
    if(mobile)await id('preview').tap({position:pos})
    else await id('preview').click({position:pos})
  }
  await fill('motion','2,2')
  await fill('startTarget','')
  await mark(35,70)
  assert.equal(await id('startTarget').inputValue(),'35,70')
  await tap('workspace-0')
  await press(row('pickframe').nth(3))
  await ready()
  await page.waitForFunction(()=>document.getElementById('frameName').textContent==='light3.fit')
  await mark(65,55)
  const rate=await id('motion').inputValue()
  assert.deepEqual(rate.split(',').map(Number),[12,-6])
  await id('prediction').waitFor()
  // Typed CSS serializes percentages with fewer digits. Check the actual
  // detector coordinates before layout and the visible marker after layout.
  const point=await id('prediction').evaluate(e=>[
    parseFloat(e.style.getPropertyValue('--predicted-x'))*1.28-0.5,
    parseFloat(e.style.getPropertyValue('--predicted-y'))*1.12-0.5])
  const distance=await page.evaluate(()=>{
    const r=document.getElementById('preview').getBoundingClientRect()
    const q=document.getElementById('prediction').getBoundingClientRect()
    return Math.hypot(q.x+q.width/2-r.x-r.width*(65.5/128),q.y+q.height/2-r.y-r.height*(55.5/112))
  })
  assert.ok(distance<0.5,'predicted center off by '+distance+' CSS px')
  assert.ok(Math.hypot(point[0]-65,point[1]-55)<1e-6,JSON.stringify(point))
  await tap('workspace-2')
  const csv=await fs.readFile(path.join(root,'timed-follow.csv'))
  assert.ok(csv.equals(await download('alignmentReport')))
  assert.equal(await id('frameName').textContent(),'light3.fit')
  assert.equal(await id('motion').inputValue(),rate)
  await tap('workspace-0')
  await press(page.locator('summary').filter({hasText:'Session'}))
  const session=await download('saveList')
  const manifest=path.join(folder,'session.bmoon')
  await fs.writeFile(manifest,session,{flag:'wx'})
  const saved=JSON.parse(session)
  assert.deepEqual(saved[0].slice(0,4),['Blood Moon 3','track-utc:'+rate+',35,70','mean','3'])
  const expected=await fs.readFile(path.join(root,'follow.fit'))
  execFileSync(cli,['session','stack',manifest,'replayed.fit',...inputs.toReversed()],{cwd:folder,timeout:60000})
  assert.ok(expected.equals(await fs.readFile(path.join(folder,'replayed.fit'))))
  await page.reload()
  await add(inputs.toReversed())
  await id('manifest').setInputFiles(manifest)
  await page.waitForFunction(()=>document.getElementById('frameName').textContent==='light3.fit')
  await ready()
  await tap('workspace-2')
  assert.equal(await id('motionUnit').inputValue(),'utc')
  assert.equal(await id('motion').inputValue(),rate)
  assert.equal(await id('startTarget').inputValue(),'35,70')
  await tap('integrate')
  await id('saveMaster').waitFor()
  await tap('saveMaster')
  const master=await download('download')
  assert.ok(expected.equals(master))
  await fs.writeFile(path.join(folder,'master.fit'),master,{flag:'wx'})
  execFileSync(cli,['info','master.fit'],{cwd:folder,timeout:30000})
  // A report failure must be recoverable without starting a stack.
  await page.reload()
  const lost=path.resolve(root,'lost.fit')
  await add(inputs.with(2,lost))
  await tap('workspace-2')
  await id('align').selectOption('track')
  await id('method').selectOption('mean')
  await id('motionUnit').selectOption('utc')
  await fill('motion','12,-6')
  await fill('startTarget','35,70')
  for(const key of ['alignmentReport','integrate']){
    await tap(key)
    await page.waitForFunction(()=>document.getElementById('stackError').textContent.includes('target'))
    const error=await id('stackError').textContent()
    assert.ok(!error.includes('registration=')&&!error.includes('Light 3 ·'),error)
    assert.match(error,/lost\.fit/)
    assert.equal(await id('inspectFailure').textContent(),'Review frame 3')
    assert.equal(await id('integrate').textContent(),'Retry report')
    assert.ok(await id('saveMaster').isHidden())
  }
  await tap('inspectFailure')
  await ready()
  assert.equal(await id('frameName').textContent(),'lost.fit')
  await tap('includeCurrent')
  assert.equal(await id('integrate').textContent(),'Stack 3 lights')
  await tap('workspace-2')
  assert.equal(await id('motion').inputValue(),'12,-6')
  assert.equal(await id('startTarget').inputValue(),'35,70')
  const good=execFileSync(cli,['registration','--track-utc=12,-6,35,70',inputs[0],inputs[1],inputs[3]],{cwd:folder,timeout:30000})
  assert.ok(good.equals(await download('alignmentReport')))
  assert.ok(await id('saveMaster').isHidden())
  // Light indices differ from file rows when calibration files are interleaved.
  await page.reload()
  const bias=path.resolve(root,'bias.fit')
  await add([inputs[0],bias,lost,inputs[3]])
  await tap('workspace-2')
  await id('align').selectOption('track')
  await id('method').selectOption('mean')
  await id('motionUnit').selectOption('utc')
  await fill('motion','12,-6')
  await fill('startTarget','35,70')
  for(const key of ['calibratedReport','integrate']){
    await page.evaluate(()=>{
      const el=document.getElementById('status')
      el.dataset.jobs=''
      const watch=new MutationObserver(()=>{
        el.dataset.jobs+='|'+el.textContent
        if(el.textContent.startsWith('Frame '))watch.disconnect()
      })
      watch.observe(el,{childList:true,subtree:true,characterData:true})
    })
    await tap(key)
    await page.waitForFunction(()=>document.getElementById('stackError').textContent.includes('target'))
    assert.match(await id('status').getAttribute('data-jobs'),/Checking calibrated alignment/)
    assert.equal(await id('inspectFailure').textContent(),'Review frame 3')
    assert.match(await id('stackError').textContent(),/lost\.fit/)
    assert.equal(await id('integrate').textContent(),'Retry report')
    assert.ok(await id('saveMaster').isHidden())
  }
  await tap('inspectFailure')
  await ready()
  await tap('includeCurrent')
  assert.equal(await id('integrate').textContent(),'Calibrate & stack 2 lights')
  await tap('workspace-2')
  const corrected=execFileSync(cli,['registration','--track-utc=12,-6,35,70','--roles=LBL',inputs[0],bias,inputs[3]],{cwd:folder,timeout:30000})
  assert.ok(corrected.equals(await download('calibratedReport')))
  // Inspect a real row from the diagnostic, undo the exclusion, and
  // retry with the three elapsed offsets unchanged by the missing light.
  await page.reload()
  const bad=path.resolve(root,'bad0.fit')
  await add(inputs.with(1,bad))
  await tap('workspace-2')
  await id('align').selectOption('track')
  await id('method').selectOption('mean')
  await id('motionUnit').selectOption('utc')
  await fill('motion','12,-6')
  assert.match(await id('stackError').textContent(),/bad0\.fit .*UTC/)
  assert.ok(await id('integrate').isDisabled())
  assert.ok(await id('alignmentReport').isDisabled())
  await tap('inspectFailure')
  await ready()
  assert.equal(await id('frameName').textContent(),'bad0.fit')
  await tap('includeCurrent')
  assert.ok(!(await row('include').nth(1).isChecked()))
  await tap('undoChoice')
  assert.ok(await row('include').nth(1).isChecked())
  assert.ok(await id('integrate').isDisabled())
  if(mobile)await tap('includeCurrent')
  else await row('pickframe').nth(1).press('Space')
  await tap('integrate')
  await id('saveMaster').waitFor()
  await tap('saveMaster')
  assert.ok((await download('download')).equals(await fs.readFile(path.join(root,'missed.fit'))))
  assert.deepEqual(errors,[])
}

withSite(async base=>{
  await fs.mkdir(output)
  for(const mobile of [false,true]){
    const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
    const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1170,height:800},
      isMobile:mobile,hasTouch:mobile,acceptDownloads:true})
    page.setDefaultTimeout(7500)
    try{
      await scenario(page,base,mobile)
      console.log(mobile?'WebKit':'Chrome',before||mode==='pre-report'?'baseline':'motion, report, prediction, relink, export and reopen passed')
    }catch(e){
      await page.screenshot({path:path.join(output,'failure.png')})
      console.error(await page.locator('#status').textContent({timeout:1500}).catch(()=>''))
      throw e
    }finally{await browser.close()}
  }
}).catch(e=>{console.error(e);process.exitCode=1})
