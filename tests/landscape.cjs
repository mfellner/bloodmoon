// Run after make web-test with the Playwright package and WebKit installed.
// Only serves the generated public site, on an ephemeral loopback port.
const { chromium, webkit } = require('playwright')
const withSite = require('./site.cjs')
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const path = require('node:path')
const root = path.resolve('build/site')

async function check(p,base) {
  const layouts = [[874,296],[844,390],[667,290],[568,272],[760,590],[320,568],[355,667],[375,667],[390,844]]
  const control = id => p.locator('#'+id)
  const tap = id => control(id).tap()
  const resize = async (width,height) => {
    await p.setViewportSize({width,height})
    await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>{
      requestAnimationFrame(()=>requestAnimationFrame(()=>done()))
    })))
  }
  async function observe(name) {
    const seen = await p.evaluate(()=>{
      const photo = document.getElementById('photo').getBoundingClientRect()
      const selectors = ['header button','.toolbar button','.caption button','#tabs button',
        '#reviewTabs button','#reviewStats button','#runStack button','footer .release','#choose','#clear','#sheet','#cancel']
      if (innerWidth>=568 && innerHeight<=360 && innerWidth>innerHeight) {
        selectors.push('#role','#undoChoice','#rows>div:first-child>button','#rows>div:first-child>label','#rows>div:first-child>input')
      }
      const bad = Array.from(document.querySelectorAll(selectors.join(','))).filter(el=>{
        if (!el.offsetWidth || !el.offsetHeight) return false
        const a = el.getBoundingClientRect()
        const filename = el.id.startsWith('pickframe-') && el.title===el.firstChild.textContent &&
          getComputedStyle(el).textOverflow==='ellipsis'
        return (el.tagName==='BUTTON' && ((!filename && el.scrollWidth>el.clientWidth+1) || el.scrollHeight>el.clientHeight+1)) ||
          a.x < 0 || a.y < 0 || a.right > innerWidth+1 || a.bottom > innerHeight+1 ||
          !el.contains(document.elementFromPoint(a.x+a.width/2,a.y+a.height/2))
      }).map(el=>el.id || el.className)
      if (innerWidth>=568 && innerHeight<=460 && innerWidth>innerHeight) {
        const bottom=document.querySelector('footer').getBoundingClientRect().top
        for(const id of ['frameName','frameState','displayMode','displayShort','title']) {
          const el=document.getElementById(id)
          if(!el?.offsetHeight) continue
          const a=el.getBoundingClientRect()
          if(a.bottom>bottom+.25 || a.y<photo.bottom-.25 || a.height<10) bad.push(id+' clipped')
        }
      }
      const small = Array.from(document.querySelectorAll(selectors.join(','))).filter(el=>
        el.offsetWidth && el.offsetHeight && (el.offsetWidth < 44 || el.offsetHeight < 44)
      ).map(el=>(el.id || el.className)+' '+el.offsetWidth+'x'+el.offsetHeight)
      return {small,width:innerWidth,height:innerHeight,total:document.documentElement.scrollWidth,
        size:Math.round(photo.width),bad}
    })
    console.log(name,seen.width,seen.height,seen.size,seen.bad)
    if (seen.small.length) console.log('Under 44',seen.small.join(', '))
    assert.equal(seen.width,seen.total)
    assert.deepEqual(seen.bad,[])
    assert.deepEqual(seen.small,[],'Editor controls and revision links must have a 44 by 44 hit target')
    if (seen.width===874 && seen.height===296) assert.ok(seen.size>=176)
    if (seen.width===568 && seen.height===272) assert.ok(seen.size>=152)
  }
  await p.goto(base+'/app/')
  await p.waitForFunction(()=>document.querySelector('#status').textContent==='Ready')
  for (const [w,h] of layouts) {
    await resize(w,h)
    await observe('Develop')
  }
  await tap('tab-measure')
  await resize(874,296)
  await tap('actual')
  assert.equal((await control('photo').boundingBox()).width,1280)
  await resize(390,844)
  assert.equal((await control('photo').boundingBox()).width,1280)
  assert.equal(await control('tab-measure').getAttribute('aria-pressed'),'true')
  if(await control('zoomMenu').isVisible()) await tap('zoomMenu')
  await tap('fit')
  if(await control('zoomDone').isVisible()) await tap('zoomDone')
  await tap('stack')
  const sample = await fs.readFile(path.join(root,'orion.jpg'))
  const files = [1,2,3].map(i=>({name:'long-observing-night-'.repeat(6)+i+'.jpg',
    mimeType:'image/jpeg',buffer:sample}))
  await resize(320,568)
  await control('multi').setInputFiles(files)
  await observe('Load long filenames')
  await p.waitForFunction(()=>document.querySelectorAll('[id^=desc-]').length===3 &&
    Array.from(document.querySelectorAll('[id^=desc-]')).every(el=>el.textContent.includes('1280')))
  await resize(568,272)
  await observe('First row')
  const first = p.locator('[id^=include-]').first()
  const touchBox = p.locator('#rows label').first()
  assert.ok(await first.isChecked())
  const hit=await first.boundingBox()
  assert.ok(hit.width>=44&&hit.height>=44,'The checkbox itself needs a full touch target')
  for(const [x,y] of [[4,4],[40,4],[40,40],[4,40],[22,22]]) {
    await touchBox.tap({position:{x,y}})
    assert.equal(await first.isChecked(),false,'Exclude at '+x+','+y)
    await touchBox.tap({position:{x,y}})
    assert.ok(await first.isChecked(),'Include at '+x+','+y)
  }
  await first.focus()
  await p.keyboard.press('Space')
  assert.equal(await first.isChecked(),false)
  await p.keyboard.press('Space')
  assert.ok(await first.isChecked())
  const pin = p.locator('[id^=pin-]').nth(1)
  await pin.tap()
  await p.locator('[id^=pickframe-]').last().tap()
  await p.waitForFunction(()=>document.getElementById('frameName').textContent.endsWith('3.jpg'))
  await tap('includeCurrent')
  for (const [w,h] of layouts) {
    await resize(w,h)
    assert.equal(await pin.getAttribute('aria-pressed'),'true')
    assert.match(await control('frameState').textContent(),/3 .*Excluded.*Ref 2/)
    assert.equal(await control('frameName').textContent(),files[2].name)
    await control('reviewBody').evaluate(el=>{el.scrollTop=0})
    await observe('Stack')
    const body=await control('reviewBody').boundingBox()
    assert.ok(body.height>=60, w+'×'+h+' frame viewport '+body.height)
  }
  await resize(320,568)
  for (const label of ['Expand photo','Expand tools','Restore layout']) {
    assert.equal(await control('sheet').innerText(),label)
    await observe(label)
    const area = await control('reviewBody').boundingBox()
    assert.ok(area.height>=60, label + ' needs space for a frame row, measured ' + area.height)
    await touchBox.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    const rect = await touchBox.boundingBox()
    assert.ok(rect.height>=44 && rect.y>=area.y && rect.y+rect.height<=area.y+area.height)
    assert.equal(await pin.getAttribute('aria-pressed'),'true')
    await tap('sheet')
  }
  await tap('integrate')
  await p.waitForSelector('#resultActions:not([hidden])')
  for (const [w,h] of layouts) {
    await resize(w,h)
    await observe('Result')
  }
}

// Feed a two-contact gesture through the browser input queue. This is
// touch emulation with Chrome, separate from the WebKit layout checks.
async function pinch(base) {
  const browser = await chromium.launch({channel:'chrome'})
  try {
    const p = await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844}})
    const input = await p.context().newCDPSession(p)
    const photo = p.locator('#photo')
    const bounds = () => photo.boundingBox()
    await p.goto(base+'/app/')
    await p.waitForFunction(()=>document.querySelector('#status').textContent==='Ready')
    const before = await bounds()
    const x = Math.round(before.x + before.width/2)+10
    const y = Math.round(before.y + before.height/2)+20
    const contacts = (d,dx,dy)=>[
      {x:x+dx-d,y:y+dy,id:1}, {x:x+dx+d,y:y+dy,id:2}
    ]
    const touch = (type,touchPoints)=>input.send('Input.dispatchTouchEvent',{type,touchPoints})
    const repaint = ()=>p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>{
      requestAnimationFrame(()=>requestAnimationFrame(()=>r()))
    })))
    await touch('touchStart',contacts(35,0,0))
    for (let i=1;i<=5;i++) await touch('touchMove',contacts(35+11*i,3*i,2*i))
    await touch('touchEnd',[])
    await repaint()
    const after = await bounds()
    const dx = after.x+after.width*(x-before.x)/before.width-x-15
    const dy = after.y+after.height*(y-before.y)/before.height-y-10
    console.log('Pinch midpoint residual in CSS pixels',dx,dy)
    assert.ok(Math.abs(after.width-before.width*90/35)<=1)
    assert.ok(Math.hypot(dx,dy)<=1)
    const center = async () => {
      const area = await p.locator('#viewport').boundingBox()
      const a = await bounds()
      return [(area.x+area.width/2-a.x)/a.width,(area.y+area.height/2-a.y)/a.height]
    }
    const a = await center()
    await p.setViewportSize({width:874,height:296})
    await repaint()
    const b = await center()
    const field = await bounds()
    const offset = Math.hypot(field.width*(a[0]-b[0]),field.height*(a[1]-b[1]))
    console.log('Center shift after rotation in CSS pixels',offset)
    assert.ok(offset<=1)
  } finally { await browser.close() }
}

async function main(base) {
  const gestures = process.argv.includes('--touch')
  for (const engine of gestures ? [webkit,chromium] : [webkit]) {
    const browser = await engine.launch(engine===chromium ? {channel:'chrome'} : {})
    try {
      console.log(engine.name())
      const page = await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:874,height:296}})
      page.setDefaultTimeout(15000)
      await check(page,base)
    } finally { await browser.close() }
  }
  if (gestures) await pinch(base)
}
withSite(main).catch(e=>{console.error(e);process.exitCode=1})
