// End-to-end local movement of public SCI frames. Never use private files.
const {chromium,webkit}=require('playwright')
const {createHash}=require('node:crypto')
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const path=require('node:path')
const withSite=require('./site.cjs')

const [planes,motion,masters,name,engine,shots]=process.argv.slice(2)
assert.ok(/^kb(88|82|27|24)-(full|gap)$/.test(name))
assert.ok(engine==='chrome'||engine==='webkit')
const touch=engine==='webkit'
const hash=z=>createHash('sha256').update(z).digest('hex')
const read=(dir,file)=>fs.readFile(path.join(dir,file))

withSite(async base=>{
  const trial=JSON.parse(await read(motion,'motion.json')).trials[name]
  const method=trial.methods.utc_refined
  const report=await read(motion,name+'-utc_refined.csv')
  const expected=hash(await read(masters,name+'.fit'))
  const files=trial.ids.map(id=>path.resolve(planes,id+'.fit'))
  const audit=JSON.parse(await read(planes,'audit.json'))
  const verify=async()=>{
    for(const [i,f] of files.entries()){
      const match=audit.images.find(r=>r.id===trial.ids[i])
      assert.equal(hash(await fs.readFile(f)),match.planes.SCI.sha256)
    }
  }
  await verify()
  assert.equal(method.status,0)
  assert.equal(hash(report),method.csv)
  const values=method.option.split('=')[1].split(',')
  const rate=values.slice(0,2).join(','),mark=values.slice(2).join(',')
  const portrait=touch?{width:390,height:844}:{width:1170,height:800}
  const landscape=touch?{width:844,height:390}:{width:760,height:590}
  const dir=path.join(shots,engine+'-'+name)
  await fs.mkdir(dir)
  const browser=touch?await webkit.launch():await chromium.launch({channel:'chrome'})
  let page
  try{
    page=await browser.newPage({viewport:portrait,isMobile:touch,hasTouch:touch,acceptDownloads:true})
    page.setDefaultTimeout(25000)
    const issues=[]
    const origin=new URL(base).origin
    page.on('pageerror',()=>issues.push('script error'))
    page.on('request',req=>{
      if(req.method()!=='GET'||(!req.url().startsWith('blob:')&&new URL(req.url()).origin!==origin))issues.push('unexpected request')
    })
    const id=k=>page.locator('#'+k)
    const press=el=>touch?el.tap():el.click()
    const tap=k=>press(id(k))
    const status=async label=>page.waitForFunction(t=>document.getElementById('status').textContent.startsWith(t),label,{timeout:120000})
    const download=async key=>{
      const [item]=await Promise.all([page.waitForEvent('download',{timeout:150000}),tap(key)])
      assert.equal(await item.failure(),null)
      return fs.readFile(await item.path())
    }
    const fill=async(k,value)=>{
      await id(k).fill(value)
      await id(k).press('Tab')
      assert.equal(await id(k).inputValue(),value)
    }
    const shot=async label=>{
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
      await page.screenshot({path:path.join(dir,label+'.png')})
    }
    await page.goto(base+'/app/')
    await tap('stack')
    const start=performance.now()
    await id('multi').setInputFiles(files,{timeout:120000})
    await id('cancel').waitFor({state:'hidden',timeout:150000})
    await id('preview').waitFor()
    assert.equal(await page.locator('[id^=pickframe-]').count(),files.length)
    const first=await id('frameName').textContent()
    assert.equal(first,path.basename(files[0]))
    console.log(engine,name,'review ms',Math.round(performance.now()-start))
    await tap('workspace-2')
    await id('align').selectOption('track')
    await id('method').selectOption('mean')
    await id('motionUnit').selectOption('utc')
    await fill('motion',rate)
    await fill('startTarget',mark)
    await id('prediction').waitFor()
    assert.equal(await id('stackError').textContent(),'')
    const readout=async()=>{
      assert.equal(await id('motion').inputValue(),rate)
      assert.equal(await id('motion').getAttribute('aria-describedby'),'rateReadout')
      assert.equal(await id('rateReadout').isVisible(),rate.length>12)
      if(rate.length>12){
        assert.match(await id('rateReadout').textContent(),/^X ≈ -?[\d.e+-]+\s+Y ≈ -?[\d.e+-]+$/)
        if(name.startsWith('kb88-'))assert.equal(await id('rateReadout').textContent(),'X ≈ -0.31984   Y ≈ 0.12794')
        assert.ok(await id('rateReadout').evaluate(el=>el.clientWidth>=140&&el.scrollWidth<=el.clientWidth))
      }
      assert.equal(await id('alignmentReport').isEnabled(),true)
      assert.equal(await id('stackError').textContent(),'')
    }
    await readout()
    await shot('track')
    const check=performance.now()
    assert.equal(hash(await download('alignmentReport')),method.csv)
    console.log(engine,name,'report ms',Math.round(performance.now()-check))
    await tap('integrate')
    await status('Registering')
    const cancel=performance.now()
    await tap('cancel')
    await status('Cancelled')
    const elapsed=performance.now()-cancel
    console.log(engine,name,'cancel ms',Number(elapsed.toFixed(2)))
    assert.ok(elapsed<=500)
    assert.equal(await id('frameName').textContent(),first)
    assert.equal(await id('motionUnit').inputValue(),'utc')
    assert.equal(await id('motion').inputValue(),rate)
    assert.equal(await id('startTarget').inputValue(),mark)
    await page.setViewportSize(landscape)
    await shot('retry')
    await readout()
    const stack=performance.now()
    await tap('integrate')
    await id('saveMaster').waitFor({timeout:180000})
    console.log(engine,name,'retry ms',Math.round(performance.now()-stack))
    await shot('master')
    await tap('saveMaster')
    const master=await download('download')
    assert.equal(hash(master),expected)
    await page.setViewportSize(portrait)
    await page.reload()
    await id('pick').setInputFiles({name:'apophis-master.fit',mimeType:'application/fits',buffer:master})
    await page.waitForFunction(()=>!document.getElementById('cancel').offsetHeight&&document.body.textContent.includes('apophis-master.fit'))
    await shot('reopened')
    assert.deepEqual(issues,[])
    await verify()
    console.log(engine,name,'CSV, cancel, retry and FITS reopen matched',expected)
  }catch(err){
    if(page&&!page.isClosed()){
      await page.screenshot({path:path.join(dir,'failure.png')}).catch(()=>{})
      console.error(await page.evaluate(()=>['status','stackCount','stackError'].map(k=>document.getElementById(k)?.textContent)).catch(()=>[]))
    }
    throw err
  }finally{await browser.close()}
}).catch(e=>{console.error(e.message.slice(0,260),e.stack.split('\n').filter(l=>l.includes('apophis_browser')).slice(0,2));process.exitCode=1})
