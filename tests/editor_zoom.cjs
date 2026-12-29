// Exercise a real page zoom in two disposable browser profiles. The window
// and device scale stay constant. The CSS viewport halves, pinch remains 1.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const os=require('node:os')
const path=require('node:path')
const withSite=require('./site.cjs')
const out=process.env.BLOODMOON_CAPTURES

async function run(base,zoom){
  const profile=await fs.mkdtemp(path.join(os.tmpdir(),'bloodmoon-zoom-'))
  try{
    await fs.mkdir(path.join(profile,'Default'))
    const level=Math.log(zoom)/Math.log(1.2)
    const prefs={partition:{default_zoom_level:{x:level}}}
    await fs.writeFile(path.join(profile,'Default','Preferences'),JSON.stringify(prefs))
    const context=await chromium.launchPersistentContext(profile,{
      channel:'chrome',headless:true,viewport:null,args:['--window-size=1280,920','--force-device-scale-factor=1']
    })
    try{
      const page=context.pages()[0]
      const get=id=>page.locator('#'+id)
      page.setDefaultTimeout(7500)
      await page.goto(base+'/app/')
      await page.locator('#export:enabled').waitFor()
      const metric=await page.evaluate(()=>[innerWidth,innerHeight,devicePixelRatio,visualViewport.scale])
      console.log(zoom+'× browser',metric)
      assert.equal(metric[2],zoom)
      assert.equal(metric[3],1)
      const capture=async name=>{
        if(!out)return
        // At non-default browser zoom a CSS-sized screenshot clip may
        // omit part of the window. Request the whole browser surface.
        const session=await context.newCDPSession(page)
        try{
          const {data}=await session.send('Page.captureScreenshot',{format:'png',fromSurface:true})
          const png=Buffer.from(data,'base64')
          assert(Math.abs(png.readUInt32BE(16)-metric[0]*zoom)<=1)
          assert(Math.abs(png.readUInt32BE(20)-metric[1]*zoom)<=1)
          await fs.writeFile(path.join(out,'zoom-'+zoom+'-'+name+'.png'),png)
        }finally{await session.detach()}
      }
      const focused=async id=>{
        const state=await get(id).evaluate(el=>{
          const r=el.getBoundingClientRect()
          return [el===document.activeElement,el.matches(':focus-visible'),el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))]
        })
        assert.deepEqual(state,[true,true,true],id+' must have visible keyboard focus')
      }
      const ready=async()=>{
        await page.locator('#export:enabled').waitFor()
        await page.waitForFunction(()=>document.getElementById('cancel').hidden)
      }
      await capture('develop')
      assert.deepEqual(await page.evaluate(()=>{
        const errors=[]
        for(const el of document.querySelectorAll('#bar button,.toolbar button,#tabs button,.caption button')){
          const r=el.getBoundingClientRect()
          if(!r.width||!r.height)continue
          if(r.left<0||r.top<0||r.right>innerWidth+1||r.bottom>innerHeight+1||
             !el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))||
             el.scrollWidth>el.clientWidth+1||el.scrollHeight>el.clientHeight+1)errors.push(el.id)
        }
        if(document.documentElement.scrollWidth>innerWidth+1)errors.push('horizontal overflow')
        return errors
      }),[])
      const tabs=await get('tabs').boundingBox()
      await page.keyboard.press('Tab')
      await get('number-2').focus()
      await focused('number-2')
      await page.keyboard.press('ArrowDown')
      await ready()
      assert(Number(await get('number-2').inputValue())<0)
      assert.deepEqual(await get('tabs').boundingBox(),tabs)
      await capture('value')
      await get('export').focus()
      await page.keyboard.press('Enter')
      await focused('close-output')
      await page.keyboard.press('Tab')
      await focused('source')
      await get('source').selectOption('pipeline')
      assert.match(await get('exportSummary').innerText(),/Processed master.*FITS/)
      for(const id of ['format','filename','download']){
        await page.keyboard.press('Tab')
        await focused(id)
      }
      await capture('export')
      await page.keyboard.press('Escape')
      await focused('export')
      assert.deepEqual(await get('tabs').boundingBox(),tabs)
      assert(Number(await get('number-2').inputValue())<0)
      return metric
    }finally{await context.close()}
  }finally{await fs.rm(profile,{recursive:true,force:true})}
}

withSite(async base=>{
  if(out)await fs.mkdir(out)
  const a=await run(base,1),b=await run(base,2)
  for(const i of [0,1])assert(Math.abs(a[i]-2*b[i])<=1)
}).catch(e=>{console.error(e);process.exitCode=1})
