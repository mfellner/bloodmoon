// Requires Playwright, Chrome and WebKit. Run after make web-test.
const {chromium,webkit} = require('playwright')
const assert = require('node:assert/strict')
const withSite = require('./site.cjs')

async function check(p,base,mode) {
  const requests = []
  const errors = []
  p.on('pageerror',e=>errors.push(e.message))
  p.on('crash',()=>errors.push('Page crashed'))
  p.on('request',req=>{
    if (new URL(req.url()).origin===base) requests.push([new URL(req.url()).pathname,req.method()])
  })
  const loc = id=>p.locator('#'+id)
  const pick = async () => {
    const [chooser] = await Promise.all([p.waitForEvent('filechooser'),loc('open').click()])
    await chooser.setFiles({name:'selected.ppm',mimeType:'image/x-portable-pixmap',
      buffer:Buffer.concat([Buffer.from('P6\n3 2\n255\n'),Buffer.alloc(18,42)])})
    await p.waitForFunction(()=>document.querySelector('#title').textContent==='selected.ppm')
  }
  let release
  const pause = new Promise(resolve=>release=resolve)
  let workers = 0
  await p.route('**/host/task.mjs*',async route=>{
    workers++
    if (mode==='worker' && workers===1) return route.fulfill({status:503,body:'Unavailable'})
    await route.continue().catch(()=>{})
  })
  let calls = 0
  let started
  const first = new Promise(resolve=>started=resolve)
  await p.route('**/engine.wasm*',async route=>{
    calls++
    if (calls===1) {
      started()
      if (mode==='fail') return route.fulfill({status:503,body:'Unavailable'})
      if (mode==='cancel') await pause
    }
    await route.continue().catch(()=>{})
  })
  try {
    await p.goto(base+'/app/')
    await Promise.race([first,p.waitForFunction(()=>document.querySelector('#status').textContent.includes('Could not'))])
    if (mode==='fail' || mode==='worker') {
      await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('Try again'))
    } else if (mode==='ready') {
      await p.waitForFunction(()=>document.querySelector('#status').textContent==='Ready')
    }
    await pick()
    release()
    await loc('screen').click()
    await p.waitForFunction(()=>document.querySelector('#cancel').hidden)
    assert.equal(await loc('title').textContent(),'selected.ppm')
    assert.deepEqual(await loc('canvas').evaluate(el=>[el.width,el.height]),[3,2])
    if (mode==='worker') {
      // The script response and the engine fetch can finish in either order.
      assert.equal(workers,2)
      assert.ok(calls===1 || calls===2)
    } else assert.equal(calls,mode==='ready'?1:2)
    assert.equal(requests.filter(([path])=>path==='/app/').length,1)
    assert.ok(requests.every(([,method])=>method==='GET'))
    assert.deepEqual(errors,[])
    console.log(mode, 'engine requests',calls,'selected image retained')
  } finally { release() }
}

withSite(async base=>{
  for (const [type,width,height] of [[chromium,1440,900],[webkit,390,844]]) {
    const browser = await type.launch(type===chromium?{channel:'chrome'}:{})
    console.log(type.name(),width,height)
    try {
      for (const mode of ['ready','cancel','fail','worker']) {
        const p = await browser.newPage({viewport:{width,height},isMobile:type===webkit,hasTouch:type===webkit})
        p.setDefaultTimeout(12000)
        try { await check(p,base,mode) } finally { await p.close() }
      }
    } finally { await browser.close() }
  }
}).catch(e=>{console.error(e);process.exitCode=1})
