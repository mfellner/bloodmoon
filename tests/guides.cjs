// A non-first pin changes light order. Detector calibrations and excluded
// rows must still map to the right file in both browser worker paths.
const {chromium,webkit}=require('playwright')
const assert=require('node:assert/strict')
const withSite=require('./site.cjs')

function file(name,turned=false,sky=true){
  const w=240,h=192,n=w*h
  const cards={SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:w,NAXIS2:h,EXPTIME:60}
  const text=Object.entries(cards).map(([k,v])=>(k.padEnd(8)+'= '+String(v).padStart(20)).padEnd(80))
  const header=Buffer.from((text.join('')+'END').padEnd(2880))
  const data=Buffer.alloc(Math.ceil((n*4)/2880)*2880)
  if(sky){
    for(const p of [8687,5179,12872,10864,27541,19751,37103,32808,38984,26909,30405,35928]){
      for(let y=-7;y<=7;y++)for(let x=-7;x<=7;x++){
        const at=(turned?n-1-p:p)+y*w+x
        data.writeFloatBE((100+p%71)*Math.exp(-(x*x+y*y)/16),4*at)
      }
    }
    for(let j=0;j<46;j++){
      const x=(j*37+83)%222+9,y=(j*79+41)%170+9
      data.writeFloatBE(1200+j,4*(y*w+x))
    }
  }
  return {name:name+'.fit',mimeType:'application/fits',buffer:Buffer.concat([header,data])}
}

async function test(base,browser,total,viewport,mobile){
  const page=await browser.newPage({viewport,hasTouch:mobile,isMobile:mobile})
  page.setDefaultTimeout(15000)
  try {
    const id=name=>page.locator('#'+name)
    const row=(name,n)=>page.locator('[id^='+name+'-]').nth(n)
    const press=el=>mobile?el.tap():el.click()
    const click=name=>press(id(name))
    const ready=async()=>id('cancel').waitFor({state:'hidden'})
    const files=[file('dark',false,false),file('excluded',true),file('target-003',true),file('selected'),file('pinned')]
    while(files.length<total)files.push(file('extra-'+files.length))
    await page.goto(base+'/app/')
    await click('stack')
    await id('multi').setInputFiles(files)
    await page.waitForFunction(count=>Array.from(document.querySelectorAll('[id^=desc-]'))
      .filter(el=>el.textContent.includes('240')).length===count,total)
    await ready()
    await press(row('pin',4))
    await press(row('include',1))
    await press(row('pickframe',3))
    await ready()
    if(await id('zoomMenu').isVisible())await click('zoomMenu')
    await click('plus')
    if(await id('zoomDone').isVisible())await click('zoomDone')
    const zoom=await id('preview').evaluate(el=>el.getBoundingClientRect().width)
    await click('workspace-2')
    await id('align').selectOption('shift')
    await id('method').selectOption('mean')
    await click('integrate')
    await ready()
    assert.match(await id('stackError').textContent(),/target-003\.fit.*Rotation/)
    assert.equal(await id('frameName').textContent(),'selected.fit')
    assert.ok(await row('include',2).isChecked())
    assert.equal(await row('pin',4).getAttribute('aria-pressed'),'true')
    assert.equal(await id('inspectFailure').textContent(),'Review frame 3')
    const button=await id('inspectFailure').boundingBox()
    assert.ok(button && button.y>=0 && button.y+button.height<=viewport.height)
    if(mobile)assert.ok(button.height>=44)
    if(mobile)await click('inspectFailure')
    else await id('inspectFailure').press('Enter')
    await ready()
    assert.ok(await id('inspectFailure').isHidden())
    assert.equal(await id('frameName').textContent(),'target-003.fit')
    assert.ok(Math.abs((await id('preview').evaluate(el=>el.getBoundingClientRect().width))-zoom)<1)
    assert.ok(!(await row('include',1).isChecked()))
    await click('workspace-2')
    await id('align').selectOption('similarity')
    await click('integrate')
    await id('saveMaster').waitFor()
    console.log('Matched pinned target, retained review, retried',total,viewport)
  } finally { await page.close() }
}

withSite(async base=>{
  for(const mobile of [false,true]){
    const browser=await (mobile?webkit.launch():chromium.launch({channel:'chrome'}))
    try {
      await test(base,browser,5,mobile?{width:390,height:844}:{width:1100,height:768},mobile)
      await test(base,browser,36,mobile?{width:844,height:390}:{width:760,height:590},mobile)
    } finally { await browser.close() }
  }
}).catch(e=>{console.error(e.message.slice(0,400),e.stack.split('\n').filter(l=>l.includes('guides.cjs')).slice(0,2));process.exitCode=1})
