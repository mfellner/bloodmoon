// Interrupt the real worker at each review stage. The observer synchronizes
// the click to the visible status, even on a fast machine with tiny inputs.
const assert=require('node:assert/strict')
const {chromium,webkit}=require('playwright')
const {readFile,mkdtemp,writeFile,rm}=require('node:fs/promises')
const {execFileSync}=require('node:child_process')
const {tmpdir}=require('node:os')
const {join,resolve}=require('node:path')
const withSite=require('./site.cjs')

function light(offset,w=96,h=64) {
  const fields={SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:w,NAXIS2:h}
  const cards=Object.entries(fields).map(([k,v])=>
    (k.padEnd(8)+'= '+String(v).padStart(20)).padEnd(80))
  const header=Buffer.from((cards.join('')+'END').padEnd(2880))
  const data=Buffer.alloc(Math.ceil((w*h*4)/2880)*2880)
  for(let i=0;i<w*h;i++)data.writeFloatBE(offset+i%16,i*4)
  return Buffer.concat([header,data])
}

// The same separated sources as flip_chart in the Blood registration tests.
function chart(stars) {
  const frame=light(0,240,192)
  frame.fill(0,2880)
  if(stars)for(const p of [8687,5179,12872,10864,27541,19751,37103,32808,38984,26909,30405,35928]){
    for(let y=-7;y<=7;y++)for(let x=-7;x<=7;x++)
      frame.writeFloatBE((100+p%71)*Math.exp(-(x*x+y*y)/16),2880+4*(p+240*y+x))
  }
  if(stars)for(let j=0;j<46;j++){
    const x=(j*37+83)%222+9, y=(j*79+41)%170+9
    frame.writeFloatBE(1200+j,2880+4*(y*240+x))
  }
  return frame
}

async function test(base,engine,width,height,touch) {
  const dir=await mkdtemp(join(tmpdir(),'astro-review-'))
  const browser=await engine.launch(engine===chromium?{channel:'chrome'}:{})
  try {
    const data=[light(-20),light(-6),Buffer.from('bad FITS'),light(8),chart(true),chart(false)]
    const files=await Promise.all(data.map(async(buf,i)=>{
      const file=join(dir,'frame'+(i+1)+'.fit')
      await writeFile(file,buf,{flag:'wx',mode:0o400})
      return file
    }))
    const page=await browser.newPage({viewport:{width,height},isMobile:touch,hasTouch:touch})
    page.setDefaultTimeout(9000)
    const id=name=>page.locator('#'+name)
    const row=(name,n)=>page.locator('[id^='+name+'-]').nth(n)
    const press=el=>touch?el.tap():el.click()
    const click=name=>press(id(name))
    const button=id('inspectFailure')
    const status=id('status')
    const ready=()=>id('cancel').waitFor({state:'hidden'})
    const stopAt=label=>page.evaluate(label=>{
      const status=document.getElementById('status')
      const observer=new MutationObserver(()=>{
        if(!status.textContent.startsWith(label))return
        observer.disconnect()
        document.getElementById('cancel').click()
      })
      observer.observe(status,{childList:true,subtree:true,characterData:true})
    },label)
    async function paused(){
      await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
      assert.ok(await id('cancel').isHidden())
      assert.equal(await id('stackError').getAttribute('aria-busy'),'false')
      assert.match(await id('stackError').textContent(),/paused/i)
      assert.ok(await id('integrate').isDisabled())
      assert.equal(await button.textContent(),'Resume checks')
      const box=await button.boundingBox()
      assert.ok(box && box.x>=0 && box.y>=0 && box.x+box.width<=width &&
        box.y+box.height<=height && (!touch||box.height>=44),JSON.stringify(box))
      assert.ok(await button.evaluate(el=>el.scrollWidth<=el.clientWidth+1))
    }
    const resume=()=>touch?button.tap():button.press('Enter')
    await page.goto(base+'/app/')
    await page.locator('#export:enabled').waitFor()
    await click('stack')
    await stopAt('Previewing frame1.fit')
    await id('multi').setInputFiles(files.slice(0,4))
    await paused()
    await stopAt('Checking 2 of 4')
    await resume()
    await paused()
    assert.ok(await id('preview').isVisible())
    const image=()=>id('preview').evaluate(el=>el.toDataURL())
    const before=await image()
    await press(row('pin',0))
    assert.equal(await row('pin',0).getAttribute('aria-pressed'),'true')
    await paused()
    await press(page.locator('summary').filter({hasText:'Session'}))
    await click('saveList')
    assert.match(await status.textContent(),/Resume checks/)
    await stopAt('Checking file identity')
    await resume()
    await paused()
    assert.equal(await image(),before)
    await resume()
    await ready()
    assert.match(await id('stackError').textContent(),/frame3.fit/)
    assert.equal(await id('frameName').textContent(),'frame1.fit')
    assert.equal(await row('pin',0).getAttribute('aria-pressed'),'true')
    assert.equal(await image(),before)
    assert.ok(await button.isHidden())
    await press(row('include',2))
    assert.ok(await id('integrate').isEnabled())
    await click('workspace-2')
    await id('align').selectOption('off')
    await id('method').selectOption('mean')
    await click('workspace-0')
    const download=page.waitForEvent('download')
    await click('saveList')
    const list=join(dir,'review.bmoon')
    await (await download).saveAs(list)
    const saved=JSON.parse(await readFile(list))
    assert.deepEqual(saved[0].slice(0,5),['Blood Moon 3','off','mean','0','0'])
    assert.deepEqual(saved[2],['on','on','off','on'])
    assert.equal(saved[4].length,4)
    for(const key of saved[4])assert.match(key,/^[0-9a-f]{64}$/)
    const out=join(dir,'master.fit')
    execFileSync(resolve(process.argv[2]),['session','stack',list,out,...files.slice(0,4).toReversed()],{cwd:dir})
    const master=await readFile(out)
    for(let i=0;i<96*64;i++)assert.equal(master.readFloatBE(2880+4*i),-6+i%16)
    // An excluded file never enters the master. Its identity still has to
    // survive a cancelled read, stacking, and a return to the same list.
    await page.reload()
    await page.locator('#export:enabled').waitFor()
    await click('stack')
    await stopAt('Checking file identity')
    await id('multi').setInputFiles([files[4],files[5],files[2]])
    await paused()
    await press(row('pin',0))
    await press(row('include',2))
    assert.ok(await id('integrate').isEnabled())
    await press(page.locator('summary').filter({hasText:'Session'}))
    await click('saveList')
    assert.match(await status.textContent(),/Resume checks/)
    // A real alignment failure takes precedence over a paused read. The
    // action must open the named light, then continue the pending identity.
    await click('workspace-2')
    await id('align').selectOption('star-field')
    await id('method').selectOption('median')
    await click('integrate')
    await ready()
    assert.equal(await button.textContent(),'Review frame 2',
      [await status.textContent(),await id('stackError').textContent()].join(' / '))
    await stopAt('Checking file identity')
    await press(button)
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
    assert.equal(await id('frameName').textContent(),'frame6.fit')
    assert.equal(await row('pin',0).getAttribute('aria-pressed'),'true')
    await press(row('pin',1))
    await click('workspace-2')
    await id('align').selectOption('off')
    await id('method').selectOption('mean')
    await click('integrate')
    await id('saveMaster').waitFor()
    await click('saveMaster')
    const result=page.waitForEvent('download')
    await click('download')
    const exported=await readFile(await (await result).path())
    for(let i=0;i<240*192;i++)assert.equal(exported.readFloatBE(2880+4*i),data[4].readFloatBE(2880+4*i)/2)
    await stopAt('Checking file identity')
    await click('reviewResult')
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Cancelled')
    await click('workspace-0')
    // Changing selection is also a valid way to restart a pending check.
    await press(row('pickframe',0))
    await ready()
    assert.equal(await id('frameName').textContent(),'frame5.fit')
    assert.ok(await button.isHidden())
    assert.equal(await row('include',2).isChecked(),false)
    if(!await id('saveList').isVisible())await press(page.locator('summary').filter({hasText:'Session'}))
    const after=page.waitForEvent('download')
    await click('saveList')
    const restored=JSON.parse(await readFile(await (await after).path()))
    assert.deepEqual(restored[0].slice(0,5),['Blood Moon 3','off','mean','0','1'])
    assert.deepEqual(restored[2],['on','on','off'])
    assert.equal(restored[4][2],saved[4][2])
    for(let i=0;i<files.length;i++)assert.deepEqual(await readFile(files[i]),data[i])
    console.log(width,height,'preview, check and identity resume, pin, exclusion, signed CLI replay passed')
  } finally {
    await browser.close()
    await rm(dir,{recursive:true,force:true})
  }
}

withSite(async base=>{
  for(const args of [[chromium,1100,770,false],[chromium,760,590,false],
    [webkit,390,844,true],[webkit,844,390,true],[chromium,320,568,true],[webkit,568,272,true]])
    await test(base,...args)
}).catch(e=>{console.error(e);process.exitCode=1})
