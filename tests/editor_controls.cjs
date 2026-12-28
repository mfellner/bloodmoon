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
  console.log('History, display pixels, Help, B, Measure and zoom passed',width,height)
}

async function trial(page,url,width,height){
  page.setDefaultTimeout(4500)
  await page.goto(url+'/app/')
  const id=name=>page.locator('#'+name)
  await id('export').waitFor()
  await page.locator('#export:enabled').waitFor()
  await page.evaluate(()=>document.fonts.ready)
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
