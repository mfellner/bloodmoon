// Match the Orion fixture across sizes. Never write screenshots to the site.
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const path=require('node:path')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const out=process.env.BLOODMOON_CAPTURES
const baseline=process.env.BLOODMOON_BASELINE==='1'

async function record(page,label){
  const stats=await page.evaluate(()=>{
    const rect=el=>{
      const r=el.getBoundingClientRect()
      return [r.x,r.y,r.width,r.height].map(n=>Math.round(n*10)/10)
    }
    const photo=rect(document.getElementById('photo'))
    const controls={}
    const errors=[]
    const touch=matchMedia('(pointer:coarse)').matches
    for(const el of document.querySelectorAll('#bar button,.toolbar button,#tabs button,.caption button,#sheet')){
      if(!el.offsetWidth||!el.offsetHeight)continue
      const [x,y,w,h]=rect(el)
      const name=el.id||el.textContent.trim()
      const size=parseFloat(getComputedStyle(el).fontSize)
      controls[name]=[x,y,w,h,size]
      if(x<0||y<0||x+w>innerWidth+1||y+h>innerHeight+1||el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+1)errors.push(name+' clipped')
      if(!el.contains(document.elementFromPoint(x+w/2,y+h/2)))errors.push(name+' obstructed')
      if(touch&&(w<44||h<44))errors.push(name+' undersized')
      if(size<12)errors.push(name+' small text')
    }
    return {photo,controls,errors}
  })
  if(out){
    await page.screenshot({path:path.join(out,label+'.png')})
    await fs.writeFile(path.join(out,label+'.json'),JSON.stringify(stats,null,2))
  }
  console.log(label,'image',stats.photo.slice(2),stats.errors)
  if(!baseline)assert.deepEqual(stats.errors,[])
}


async function exercise(page,width,height){
  const button=id=>page.locator('#'+id)
  const click=id=>button(id).click()
  const ready=async()=>{
    await page.waitForFunction(()=>document.getElementById('cancel').hidden&&!document.getElementById('export').disabled)
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))))
  }
  const pixels=async()=>{
    await ready()
    return page.evaluate(()=>{
      const c=document.getElementById('canvas')
      const data=c.getContext('2d').getImageData(0,0,c.width,c.height).data
      let hash=0
      for(let i=0;i<data.length;i+=7)hash=(Math.imul(hash,31)+data[i])>>>0
      return [c.width,c.height,hash]
    })
  }
  const focused=async id=>assert.equal(await page.evaluate(()=>document.activeElement.id),id)
  const source=async expected=>{
    const visible=await button('displayMode').isVisible()?'displayMode':'displayShort'
    const el=button(visible)
    assert.equal(await el.innerText(),expected)
    assert(await el.evaluate(node=>node.scrollWidth<=node.clientWidth+1),expected+' clipped')
  }
  await ready()
  await source('Edited')
  await button('help').focus()
  await page.keyboard.press('Enter')
  assert.equal(await button('helpLinks').isVisible(),true)
  assert.deepEqual(await button('helpLinks').locator('a').evaluateAll(a=>a.map(e=>e.getAttribute('href'))),
    ['/docs/','https://github.com/mfellner/bloodmoon#install-on-macos'])
  assert(await page.evaluate(()=>document.activeElement===document.querySelector('#helpLinks a')))
  await page.keyboard.press('Escape')
  await focused('help')
  assert.equal(await button('helpLinks').isVisible(),false)
  const original=await pixels()
  await click('auto')
  // The Orion JPEG already spans the automatic black/white range.
  // Its identical settings must not create a phantom undo step.
  const auto=await pixels()
  assert.deepEqual(auto,original)
  assert(await button('undo').isDisabled())
  const field=button('number-2')
  await field.fill('-1')
  await field.press('Enter')
  const edit=await pixels()
  assert.notDeepEqual(edit,auto)
  await click('auto')
  assert.deepEqual(await pixels(),auto)
  await click('undo')
  assert.deepEqual(await pixels(),edit)
  await click('redo')
  assert.deepEqual(await pixels(),auto)
  await click('undo')
  assert.deepEqual(await pixels(),edit)
  await click('screen')
  const stretch=await pixels()
  assert.notDeepEqual(stretch,edit)
  await source(await button('displayMode').isVisible()?'Preview stretch · Preview only':'Preview only')
  assert.equal(await button('auto').innerText(),'Return to my edits')
  await click('before')
  assert.deepEqual(await pixels(),original)
  await source('Original')
  await page.keyboard.press('b')
  assert.deepEqual(await pixels(),stretch)
  await click('auto')
  assert.deepEqual(await pixels(),edit)
  await click('undo')
  assert.deepEqual(await pixels(),auto)
  await click('redo')
  assert.deepEqual(await pixels(),edit)
  const compact=await button('zoomMenu').isVisible()
  const fit=await button('photo').boundingBox()
  if(compact){
    await button('zoomMenu').focus()
    await page.keyboard.press('Enter')
    await focused('fit')
    await record(page,'zoom-'+width+'x'+height)
    await page.keyboard.press('Escape')
    await focused('zoomMenu')
    assert.equal(await button('zoomMenu').getAttribute('aria-expanded'),'false')
    await click('zoomMenu')
  }
  await click('plus')
  assert.equal(await button('fit').innerText(),'Fit')
  assert.equal(await button('zoomValue').textContent(),'1.5× fit')
  assert.ok(Math.abs((await button('photo').boundingBox()).width-1.5*fit.width)<1)
  await click('minus')
  await click('actual')
  assert.equal((await button('photo').boundingBox()).width,1280)
  assert.match(await button('zoomValue').textContent(),/× fit$/)
  if(compact){
    await click('zoomDone')
    await focused('zoomMenu')
  }
  await click('tab-measure')
  if(width===390||width===320){
    await page.setViewportSize({width:height,height:width})
    await ready()
    assert.equal((await button('photo').boundingBox()).width,1280)
    await page.setViewportSize({width,height})
    await ready()
  }
  await click('tab-light')
  if(compact)await click('zoomMenu')
  await click('fit')
  assert.ok(Math.abs((await button('photo').boundingBox()).width-fit.width)<1)
  if(compact)await click('zoomDone')
  assert.deepEqual(await pixels(),edit)
  const targets=await page.evaluate(()=>{
    const touch=matchMedia('(pointer:coarse)').matches
    const minimum=touch?44:28
    const problems=[]
    for(const id of ['auto','reset','range-2','number-2','tab-light','tab-process','tab-measure']){
      const el=document.getElementById(id)
      const r=el.getBoundingClientRect()
      if(r.width<minimum||r.height<minimum||r.left<0||r.right>innerWidth+1)
        problems.push([id,r.width,r.height])
    }
    return problems
  })
  assert.deepEqual(targets,[])
  const tabs=await button('tabs').boundingBox()
  await button('range-5').scrollIntoViewIfNeeded()
  assert.deepEqual(await button('tabs').boundingBox(),tabs)
  await click('tab-measure')
  await click('before')
  assert.deepEqual(await pixels(),original)
  assert.match(await button('measureContext').innerText(),/Original.*processed/)
  await page.keyboard.press('b')
  assert.deepEqual(await pixels(),edit)
  await click('tab-light')
  assert.equal(await button('scroll').evaluate(el=>el.scrollTop),0)
  console.log('History, display pixels, Help, B, Measure, inspector targets and zoom passed',width,height)
}


async function stackTrial(page,width,height){
  const id=name=>page.locator('#'+name)
  const click=name=>id(name).click()
  const check=async (name)=>record(page,name+'-'+width+'x'+height)
  const slot=await id('develop').boundingBox()
  await click('stack')
  await check('empty')
  if(!baseline){
    assert.equal(await id('stack').getAttribute('aria-pressed'),'true')
    assert.equal(await id('export').isVisible(),false)
    assert.equal(await page.getByRole('button',{name:/^Add frames/}).count(),1)
    assert(await id('choose').isVisible() && !await id('open').isVisible())
    const [chooser]=await Promise.all([page.waitForEvent('filechooser'),click('choose')])
    assert(chooser.isMultiple())
    await chooser.setFiles([])
  }
  const bytes=await fs.readFile('build/site/orion.jpg')
  const files=[1,2,3].map(i=>({name:'M42-00'+i+'.jpg',mimeType:'image/jpeg',buffer:bytes}))
  await id('multi').setInputFiles(files)
  await page.waitForFunction(()=>document.querySelectorAll('[id^=desc-]').length===3 &&
    [...document.querySelectorAll('[id^=desc-]')].every(el=>el.textContent.includes('1280')) &&
    document.getElementById('cancel').hidden)
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
  await check('stack')
  if(baseline)return
  const recentlyShown=async name=>page.waitForFunction(file=>document.getElementById('frameName').textContent===file&&
    document.getElementById('cancel').hidden,name)
  const nav=async()=>Promise.all(['prev','next','includeCurrent'].map(key=>id(key).boundingBox()))
  assert.deepEqual(await id('develop').boundingBox(),slot)
  assert.equal(await id('frameMapping').innerText(),'Auto stretch')
  assert(await id('prev').isDisabled())
  assert.equal(await id('includeCurrent').innerText(),'Exclude')
  const slots=await nav()
  await click('next')
  await recentlyShown(files[1].name)
  const pin=page.locator('[id^=pin-]').nth(1)
  await pin.click()
  assert.match(await pin.getAttribute('aria-label'),/^Unpin reference M42-002.jpg$/)
  await click('next')
  await recentlyShown(files[2].name)
  assert.deepEqual(await nav(),slots)
  assert(await id('next').isDisabled())
  await click('includeCurrent')
  assert.match(await id('frameState').textContent(),/Excluded.*Ref 2/)
  assert.equal(await id('includeCurrent').innerText(),'Include')
  assert.match(await id('integrate').innerText(),/2 lights/)
  await check('excluded')
  const current=page.locator('[id^=pickframe-]').last()
  await current.focus()
  await page.keyboard.press('Space')
  assert.match(await id('frameState').textContent(),/Included.*Ref 2/)
  await page.keyboard.press('Space')
  assert.match(await id('frameState').textContent(),/Excluded.*Ref 2/)
  await click('match')
  assert.equal(await id('match').getAttribute('aria-pressed'),'true')
  await page.waitForFunction(()=>document.getElementById('frameMapping').innerText==='Locked')
  await click('develop')
  assert.deepEqual(await id('develop').boundingBox(),slot)
  assert(await id('export').isVisible() && await id('open').isVisible())
  await click('stack')
  await recentlyShown(files[2].name)
  assert.match(await id('frameState').textContent(),/Excluded.*Ref 2/)
  assert.equal(await id('match').getAttribute('aria-pressed'),'true')
  const session=page.locator('summary').filter({hasText:'Session'})
  await session.click()
  await id('clear').scrollIntoViewIfNeeded()
  assert(await id('clear').evaluate(el=>{
    const box=el.getBoundingClientRect()
    return box.height>=44&&el.contains(document.elementFromPoint(box.x+box.width/2,box.y+box.height/2))
  }))
  assert.equal(await id('clear').innerText(),'Clear list')
  await session.click()
  console.log('Stack state, import, lock and navigation passed',width,height)
}

async function trial(page,url,width,height){
  page.setDefaultTimeout(4500)
  await page.goto(url+'/app/')
  const id=name=>page.locator('#'+name)
  await id('export').waitFor()
  await page.locator('#export:enabled').waitFor()
  await page.evaluate(()=>document.fonts.ready)
  if(process.env.BLOODMOON_STACK)return stackTrial(page,width,height)
  await record(page,'develop-'+width+'x'+height)
  if(baseline)return
  assert(await id('undo').isDisabled()&&await id('redo').isDisabled())
  assert.equal(await id('develop').getAttribute('aria-pressed'),'true')
  assert.equal(await id('develop').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(48, 49, 54)')
  assert.equal(await id('export').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(255, 121, 107)')
  assert.equal(await id('before').innerText(),'Original')
  assert.equal(await id('auto').innerText(),'Auto tone')
  assert.equal(await id('reset').innerText(),'Reset tone')
  await exercise(page,width,height)
}

withSite(async base=>{
  if(out)await fs.mkdir(out)
  for(const [browser,sizes] of [[chromium,[[1280,800],[760,590],[640,400]]],[webkit,[[390,844],[320,568],[844,390],[568,272]]]]){
    const mobile=browser===webkit
    const host=await browser.launch(mobile?{}:{channel:'chrome'})
    try{
      for(const [width,height] of sizes){
        const p=await host.newPage({viewport:{width,height},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1})
        try{await trial(p,base,width,height)}finally{await p.close()}
      }
    }finally{await host.close()}
  }
}).catch(e=>{console.error(e);process.exitCode=1})
