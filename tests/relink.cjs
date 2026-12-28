// Verify the saved detector view across a fresh page and a different file order.
const {chromium,webkit} = require('playwright')
const {createHash} = require('node:crypto')
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const path = require('node:path')
const os = require('node:os')
const {spawnSync} = require('node:child_process')
const withSite = require('./site.cjs')
const manifest = require('../tracking/holomon.json')

async function trial(base,engine,width,height,files) {
  const mobile=width<900
  const browser=await engine.launch(engine===chromium ? {channel:'chrome'} : {})
  try {
    const page=await browser.newPage({viewport:{width,height},isMobile:mobile,hasTouch:mobile})
    page.setDefaultTimeout(15000)
    const control=id=>page.locator('#'+id)
    const press=el=>mobile ? el.tap() : el.click()
    const click=id=>press(control(id))
    const row=name=>page.locator('[id^='+name+'-]')
    const settled=()=>page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>{
      requestAnimationFrame(()=>requestAnimationFrame(()=>done()))
    })))
    const ready=async()=>{
      await control('cancel').waitFor({state:'hidden'})
      await control('preview').waitFor()
      await settled()
    }
    const add=async paths=>{
      await click('stack')
      await control('multi').setInputFiles(paths)
      await page.waitForFunction(()=>Array.from(document.querySelectorAll('[id^=desc-]'))
        .filter(el=>el.textContent.includes('1688')).length===5)
      await ready()
    }
    const measured=async()=>page.evaluate(()=>{
      const photo=document.getElementById('photo').getBoundingClientRect()
      const view=document.getElementById('viewport').getBoundingClientRect()
      const canvas=document.getElementById('preview')
      const pixels=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data
      let checksum=0
      for (let i=0;i<pixels.length;i++) checksum=(Math.imul(checksum,31)+pixels[i])>>>0
      return {x:(view.x+view.width/2-photo.x)/photo.width,y:(view.y+view.height/2-photo.y)/photo.height,
        width:photo.width,height:photo.height,checksum}
    })
    await page.goto(base+'/app/')
    await add(files)
    await click('workspace-2')
    await control('align').selectOption('shift')
    await control('groupByDate').selectOption('night')
    await click('workspace-0')
    await press(row('pin').nth(1))
    await click('match')
    await ready()
    await press(row('pickframe').nth(3))
    await ready()
    await press(row('include').first())
    if(await control('zoomMenu').isVisible())await click('zoomMenu')
    await click('plus')
    await click('plus')
    await click('plus')
    if(await control('zoomDone').isVisible())await click('zoomDone')
    const box=await control('viewport').boundingBox()
    const x=box.x+box.width/2, y=box.y+box.height/2
    await page.mouse.move(x,y)
    await page.mouse.down()
    await page.mouse.move(x+16,y-14,{steps:4})
    await page.mouse.up()
    await press(page.locator('summary').filter({hasText:'Session'}))
    const [download]=await Promise.all([page.waitForEvent('download'),click('saveList')])
    const text=await fs.readFile(await download.path(),'utf8')
    const data=JSON.parse(text)
    assert.equal(data[0][0],'Blood Moon 3')
    assert.deepEqual(data[0].slice(3,5),['3','1'])
    assert.equal(data[3].length,8)
    const before=await measured()
    assert.ok(Math.abs(before.x-0.5)+Math.abs(before.y-0.5)>0.001)
    await page.reload()
    await add([...files].reverse())
    await control('manifest').setInputFiles(await download.path())
    await page.waitForFunction(()=>document.getElementById('frameName').textContent==='hatp16b-315.fit')
    await ready()
    const after=await measured()
    const error=Math.hypot((before.x-after.x)*1688,(before.y-after.y)*1288)
    console.log(engine.name(),width,height,'restored center error',error,'px')
    assert.ok(error<=1)
    assert.equal(before.checksum,after.checksum)
    assert.equal(before.width,after.width)
    assert.equal(before.height,after.height)
    assert.equal(await control('match').getAttribute('aria-pressed'),'true')
    assert.equal(await row('pin').nth(1).getAttribute('aria-pressed'),'true')
    assert.equal(await row('include').first().isChecked(),false)
    assert.equal(await control('groupByDate').inputValue(),'night')
    data[3][5]=data[3][6]
    await control('manifest').setInputFiles({name:'invalid.bmoon',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))})
    await page.waitForFunction(()=>document.getElementById('status').textContent.includes('mismatch'))
    await settled()
    assert.deepEqual(await measured(),after)
    assert.equal(await row('pin').nth(1).getAttribute('aria-pressed'),'true')
    // Give the browser a substitute with precisely the saved identity fields.
    // The test only changes a private copy, including the second timestamp.
    const scratch=await fs.mkdtemp(path.join(os.tmpdir(),'moon-relink-'))
    try {
      const replacement=path.join(scratch,path.basename(files[0]))
      const bytes=await fs.readFile(files[0])
      bytes[bytes.length-4096]^=1
      await fs.writeFile(replacement,bytes)
      const ms=Number(data[1][0].split(':')[1])
      assert.ok(Number.isSafeInteger(ms))
      // Stay within the saved millisecond despite conversion to fractional seconds.
      await fs.utimes(replacement,(ms+0.25)/1000,(ms+0.25)/1000)
      await page.reload()
      await add([replacement,...files.slice(1)])
      await press(page.locator('summary').filter({hasText:'Session'}))
      const [copy]=await Promise.all([page.waitForEvent('download'),click('saveList')])
      const changed=JSON.parse(await fs.readFile(await copy.path(),'utf8'))
      assert.deepEqual(changed[1],data[1])
      assert.notEqual(changed[4][0],data[4][0])
      assert.deepEqual(changed[4].slice(1),data[4].slice(1))
      await control('manifest').setInputFiles(await download.path())
      await page.waitForFunction(()=>document.getElementById('status').textContent.includes('mismatch'))
      assert.equal(await control('frameName').textContent(),path.basename(files[0]))
      assert.equal(await row('include').first().isChecked(),true)
      await page.reload()
      await add(files)
      await control('manifest').setInputFiles(await download.path())
      await page.waitForFunction(()=>document.getElementById('frameName').textContent==='hatp16b-315.fit')
      await ready()
      assert.equal(await row('include').first().isChecked(),false)
      assert.equal((await measured()).checksum,before.checksum)
      console.log(engine.name(),width,'substitution rejected, original accepted')
      // Send only the locally downloaded manifest to the headless CLI.
      const cli = process.env.BLOODMOON_CLI
      if (cli) {
        const run = (expected, ...args)=>{
          const test = spawnSync(path.resolve(cli),['session', ...args],{cwd:scratch, timeout:30000})
          assert.equal(test.status,expected,test.stderr?.toString())
          return test.stdout.toString()
        }
        const inputs = [...files].reverse()
        const list = await download.path()
        assert.match(run(0,'verify',list,...inputs),/5 exposures.*3 lights/)
        run(1,'stack',list,'bad.fit',...inputs)
        await assert.rejects(fs.stat(path.join(scratch,'bad.fit')), {code:'ENOENT'})
        run(1,'verify',list,...files.slice(1),replacement)
        await press(row('pin').nth(2))
        await click('workspace-2')
        await control('groupByDate').selectOption('all')
        await control('align').selectOption('off')
        await control('method').selectOption('mean')
        await click('workspace-0')
        const summary = page.locator('summary').filter({hasText:'Session'})
        if (!await control('saveList').isVisible()) await press(summary)
        const [shared]=await Promise.all([page.waitForEvent('download'),click('saveList')])
        const verified = await shared.path()
        const config = JSON.parse(await fs.readFile(verified,'utf8'))
        assert.deepEqual(config[0].slice(0,3),['Blood Moon 3','off','mean'])
        run(0,'stack',verified,'cli.fit','--checkpoint=cli.bmresume',...inputs)
        await click('workspace-2')
        await click('integrate')
        await click('saveMaster')
        const [master]=await Promise.all([page.waitForEvent('download'),click('download')])
        const bytes=await fs.readFile(await master.path())
        assert.ok(bytes.equals(await fs.readFile(path.join(scratch,'cli.fit'))),'CLI and Web FITS differ')
        console.log(engine.name(),width,'web list, strict refusal, CLI replay, exact FITS',bytes.length)
      }
    } finally { await fs.rm(scratch,{recursive:true,force:true}) }
  } finally { await browser.close() }
}

withSite(async base=>{
  const files=[]
  for (const name of ['hatp16b-312.fit','hatp16b-313.fit','hatp16b-314.fit','hatp16b-315.fit','reduction-001dark.fit']) {
    const file=path.resolve(process.argv[2],name)
    assert.equal(createHash('sha256').update(await fs.readFile(file)).digest('hex'),
      manifest.find(row=>row[0]===name)[1])
    files.push(file)
  }
  for (const [engine,w,h] of [[chromium,1440,900],[webkit,390,844],[webkit,844,390],[chromium,320,568]]) {
    await trial(base,engine,w,h,files)
  }
}).catch(e=>{ console.error(e);process.exitCode=1 })
