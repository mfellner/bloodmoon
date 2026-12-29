// Exercise a real TESS field in the editor. Use the same input and build of
// the CLI as tests/tess_solve.py. --before captures a pre-feature baseline.
const assert=require('node:assert/strict')
const {readFile,mkdir,writeFile}=require('node:fs/promises')
const {join}=require('node:path')
const {createHash}=require('node:crypto')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const [file,index,expected,dir]=process.argv.slice(2)
const before=process.argv.includes('--before')

async function test(page,base,mobile) {
  const local=new URL(base).origin
  const external=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.route('**/*',route=>{
    const url=new URL(route.request().url())
    if(url.origin===local||['blob:','data:'].includes(url.protocol)) return route.continue()
    external.push(url.origin)
    return route.abort()
  })
  const by=id=>page.locator('#'+id)
  const press=el=>mobile?el.tap():el.click()
  const tap=id=>press(by(id))
  const idle=()=>by('cancel').waitFor({state:'hidden'})
  const canvas=()=>by('canvas').evaluate(async el=>{
    const array=el.getContext('2d').getImageData(0,0,el.width,el.height).data
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',array))).join('.')
  })
  const sizes=mobile?[[390,844],[320,568],[844,390],[568,320]]:[[1440,900],[760,590]]
  async function capture(label) {
    for(const [width,height] of sizes){
      await page.setViewportSize({width,height})
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
      const target=by(label==='solved'?'solution':before?'identifyButton':'blindButton')
      await target.scrollIntoViewIfNeeded()
      const photo=await by('canvas').boundingBox()
      assert.ok(photo&&photo.width>100&&Math.abs(photo.width-photo.height)<1)
      const name=join(dir,label+'-'+width)
      await writeFile(name+'.json',JSON.stringify(photo),{flag:'wx'})
      await page.screenshot({path:name+'.png'})
      assert.ok(await target.isVisible())
      if(!before&&mobile)for(const id of ['blindButton','identifyButton','sipButton','catalogButton']){
        assert.ok((await by(id).boundingBox()).height>=44,id+' needs a 44 px tap target')
      }
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      assert.ok(await target.evaluate(el=>el.scrollWidth<=el.clientWidth+1))
      const box=await target.boundingBox()
      assert.ok(box.x>=0&&box.y>=0&&box.x+box.width<=width+1&&box.y+box.height<=height+1)
    }
    await page.setViewportSize({width:sizes[0][0],height:sizes[0][1]})
  }
  async function ready(){
    await page.goto(base+'/app/')
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
    const [picker]=await Promise.all([page.waitForEvent('filechooser'),tap('open')])
    await picker.setFiles(file)
    await page.waitForFunction(()=>document.getElementById('canvas').width===2048)
    await idle()
    await tap('tab-measure')
    await press(page.getByText('Identify field & catalog photometry',{exact:true}))
  }
  async function match(input){
    const [picker]=await Promise.all([page.waitForEvent('filechooser'),tap('blindButton')])
    assert.equal(picker.isMultiple(),false)
    await picker.setFiles(input)
  }
  async function fitted(){
    await page.waitForFunction(()=>document.getElementById('solution').textContent.includes('Matched 269 stars'))
    await idle()
    const detail=await by('solution').textContent()
    assert.match(detail,/2\.0706″ · 60 checks · 0\.103 px RMS · Center RA 319\.5205\d° Dec -41\.11659°/)
    return detail
  }
  async function download(button){
    const [item]=await Promise.all([page.waitForEvent('download'),tap(button)])
    return readFile(await item.path())
  }
  async function output(){
    await tap('export')
    await by('source').selectOption('pipeline')
    await by('filename').fill('sky')
    assert.equal(hash(await download('download')),hash(await readFile(expected)))
  }
  const bad={name:'broken.bmsky',mimeType:'application/octet-stream',buffer:Buffer.from('bad index')}
  async function reject(){
    await match(bad)
    await page.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
    assert.match(await by('status').textContent(),/Invalid sky index/)
  }
  page.setDefaultTimeout(15000)
  try {
    await ready()
    const pixels=await canvas()
    const display=await by('displayMode').textContent()
    await capture('index')
    if(before)return
    await reject()
    assert.equal(await canvas(),pixels)
    const cancellations=[]
    for(const phase of ['Matching stars','Developing']){
      // Wait inside the page. A callback from the test process can land
      // after the worker finishes, when no Cancel button is on screen.
      await page.evaluate(prefix=>{
        const cancel=document.getElementById('cancel')
        const status=document.getElementById('status')
        const watcher=new MutationObserver(()=>{
          if(cancel.hidden||!status.textContent.startsWith(prefix))return
          watcher.disconnect()
          const begin=performance.now()
          cancel.click()
          requestAnimationFrame(()=>{window.cancelledAt=performance.now()-begin})
        })
        window.cancelledAt=null
        watcher.observe(status,{childList:true,subtree:true,characterData:true})
      },phase)
      await match(index)
      await page.waitForFunction(()=>window.cancelledAt!==null)
      await idle()
      const elapsed=await page.evaluate(()=>window.cancelledAt)
      cancellations.push(elapsed.toFixed(2))
      assert.ok(elapsed<500)
      assert.equal(await by('status').textContent(),'Cancelled')
      assert.equal(await canvas(),pixels)
      assert.equal(await by('solution').textContent(),'')
      assert.ok(await by('undo').isDisabled())
    }
    await match(index)
    const detail=await fitted()
    const completed=await by('status').textContent()
    await by('cancel').evaluate(el=>el.click())
    assert.equal(await by('status').textContent(),completed,'A late Cancel must preserve the completed result')
    assert.equal(await by('displayMode').textContent(),display)
    assert.equal(await canvas(),pixels)
    await capture('solved')
    await reject()
    assert.equal(await by('solution').textContent(),detail)
    await tap('undo')
    await page.waitForFunction(()=>!document.getElementById('redo').disabled)
    await idle()
    assert.equal(await by('solution').textContent(),'')
    await tap('redo')
    await fitted()
    await press(page.getByText('Edit history',{exact:true}))
    const edits=await download('saveEdits')
    const tokens=JSON.parse(edits).flat().filter(x=>x.startsWith('plate='))
    assert.equal(tokens.length,1)
    assert.ok(tokens[0].length<1024&&!tokens[0].includes('bmsky'))
    await output()
    await ready()
    await by('editsFile').setInputFiles({name:'sky.bmedits',mimeType:'application/json',buffer:edits})
    await fitted()
    await output()
    assert.deepEqual(errors,[])
    assert.deepEqual(external,[])
    console.log(mobile?'WebKit':'Chrome',detail,'· cancel',cancellations,'ms · two exact exports')
  }catch(e) {
    console.error('Editor status',await by('status').textContent(),await by('status').getAttribute('class'))
    await page.screenshot({path:join(dir,'error.png')})
    throw e
  }
}
withSite(async base=>{
  await mkdir(dir)
  for(const mobile of [false,true]) {
    const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
    try {
      const viewport=mobile?{width:390,height:844}:{width:1440,height:900}
      const page=await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
      await test(page,base,mobile)
    }finally{await browser.close()}
  }
}).catch(e=>{console.error(e);process.exitCode=1})
