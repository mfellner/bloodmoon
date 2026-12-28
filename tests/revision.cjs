// Run from a checkout after make web-test. Pass the release version, full
// commit and optionally an HTTPS origin for the identical production checks.
const {chromium,webkit} = require('playwright')
const assert = require('node:assert/strict')
const withSite = require('./site.cjs')
const [version,sha] = process.argv.slice(2)
assert.match(version,/^\d+\.\d+\.\d+$/)
assert.match(sha,/^[a-f0-9]{40}$/)

async function check(browser,base,touch) {
  const layouts = touch ? [[320,568],[390,844],[844,390],[874,296],[667,290],[568,272]] : [[760,590],[1440,900]]
  const page=await browser.newPage({isMobile:touch,hasTouch:touch,viewport:{width:layouts[0][0],height:layouts[0][1]}})
  page.setDefaultTimeout(15000)
  const failures=[]
  for(const path of ['/','/docs/','/app/']) {
    await page.goto(base+path)
    if(path==='/app/') await page.waitForFunction(()=>document.querySelector('#status')?.textContent==='Ready')
    const link=page.locator('a.release')
    await link.waitFor({state:'visible'})
    assert.equal(await link.count(),1)
    assert.equal(await link.textContent(),'v'+version+' · '+sha.slice(0,8))
    assert.equal(await link.getAttribute('href'),'https://github.com/mfellner/bloodmoon/commit/'+sha)
    for(const [width,height] of layouts) {
      await page.setViewportSize({width,height})
      await page.evaluate(()=>document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))))
      const check=await link.evaluate(el=>{
        el.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})
        el.focus({preventScroll:true})
        const r=el.getBoundingClientRect()
        const points=[.05,.5,.95]
        const reachable=points.every(x=>points.every(y=>el.contains(document.elementFromPoint(r.x+x*r.width,r.y+y*r.height))))
        return {w:r.width,h:r.height,reachable,focused:document.activeElement===el,overflow:el.scrollWidth>el.clientWidth+1}
      })
      if(check.w<44 || check.h<44 || !check.reachable || !check.focused || check.overflow) failures.push({path,width,height,...check})
    }
  }
  await page.close()
  if(failures.length) console.log(failures)
  assert.equal(failures.length,0,'Each link must be readable, focusable and reachable across 44 × 44 CSS pixels')
  console.log(touch?'Touch':'Desktop',layouts.length*3,'version links passed')
}

withSite(async base=>{
  for(const engine of [webkit,chromium]) {
    const browser=await engine.launch(engine===chromium?{channel:'chrome'}:{})
    try {
      console.log(engine.name())
      for(const touch of [true,false]) await check(browser,base,touch)
    } finally { await browser.close() }
  }
}).catch(e=>{ console.error(e);process.exitCode=1 })
