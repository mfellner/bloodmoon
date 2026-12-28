// Change only disposable FITS copies. Keep both length and the reported
// modification time constant and require refusal after interactive review.
const {chromium,webkit}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const os=require('node:os')
const path=require('node:path')
const {execFileSync}=require('node:child_process')
const withSite=require('./site.cjs')

function fits(value){
  const cards={SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:192,NAXIS2:128,EXPTIME:60}
  const text=Object.entries(cards).map(([k,v])=>(k.padEnd(8)+'= '+String(v).padStart(20)).padEnd(80))
  const data=Buffer.alloc(Math.ceil((192*128*4)/2880)*2880)
  for(let i=0;i<192*128;i++)data.writeFloatBE(value+(i%7)/8,i*4)
  return Buffer.concat([Buffer.from((text.join('')+'END').padEnd(2880)),data])
}

async function trial(base,browser,dir,files,cli){
  const page=await browser.newPage()
  const by=k=>page.locator('#'+k)
  const click=k=>by(k).click()
  const stamp=new Date('2026-03-04T00:00:00Z')
  const original=await fs.readFile(files[1])
  const stage=async bytes=>{
    await fs.writeFile(files[1],bytes)
    await fs.utimes(files[1],stamp,stamp)
    const stat=await fs.stat(files[1])
    assert.equal(stat.mtimeMs,+stamp)
    assert.equal(stat.size,original.length)
  }
  const master=path.join(dir,'master-'+files.length+'.fit')
  execFileSync(cli,['stack','mean',master,...files],{cwd:dir})
  try {
    await stage(original)
    await page.goto(base+'/app/')
    await click('stack')
    await by('multi').setInputFiles(files)
    await page.waitForFunction(count=>Array.from(document.querySelectorAll('[id^=desc-]'))
      .filter(el=>el.textContent.includes('192')).length===count,files.length)
    await by('cancel').waitFor({state:'hidden'})
    await click('workspace-2')
    await by('align').selectOption('off')
    await by('method').selectOption('mean')
    const picked=await by('frameName').textContent()
    await stage(fits(90))
    await click('integrate')
    await page.waitForFunction(()=>!document.getElementById('saveMaster').hidden&&
      document.getElementById('saveMaster').offsetWidth ||
      (document.getElementById('cancel').hidden&&document.getElementById('stackError').textContent))
    const error=await by('stackError').textContent()
    const published=await by('saveMaster').isVisible()
    console.log(files.length,'altered file','result',published,'error',error.slice(0,115))
    if(published) {
      await click('saveMaster')
      const [copy]=await Promise.all([page.waitForEvent('download'),click('download')])
      const bytes=await fs.readFile(await copy.path())
      const wanted=await fs.readFile(master)
      console.log('Incorrect output sample',bytes.readFloatBE(2880),'required',wanted.readFloatBE(2880))
    }
    assert.equal(published,false)
    assert.match(error,/changed after review/i)
    assert.equal(await by('frameName').textContent(),picked)
    assert.equal(await page.locator('[id^=include-]:checked').count(),files.length)
    await stage(original)
    await click('integrate')
    await by('saveMaster').waitFor({timeout:20000})
    await click('saveMaster')
    const [download]=await Promise.all([page.waitForEvent('download'),click('download')])
    assert.ok((await fs.readFile(await download.path())).equals(await fs.readFile(master)))
    console.log('Restored private fixture and exact retry',files.length)
    const previous=await by('title').textContent()
    await click('reviewResult')
    await by('cancel').waitFor({state:'hidden'})
    await click('workspace-2')
    await by('method').selectOption('max')
    await stage(fits(90))
    await click('integrate')
    await page.waitForFunction(()=>document.getElementById('cancel').hidden &&
      /changed after review/i.test(document.getElementById('stackError').textContent))
    await click('develop')
    assert.equal(await by('title').textContent(),previous)
    await click('saveMaster')
    const [old]=await Promise.all([page.waitForEvent('download'),click('download')])
    assert.ok((await fs.readFile(await old.path())).equals(await fs.readFile(master)))
    console.log('Previous linear result preserved',files.length)
  } finally { await stage(original);await page.close() }
}

withSite(async base=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'night-stale-'))
  let browser
  try {
    const files=[]
    for(let i=0;i<33;i++){
      const file=path.join(dir,i+'.fit')
      await fs.writeFile(file,fits(i))
      files.push(file)
    }
    const cli=path.resolve(process.argv[2])
    browser=await (process.argv[3]==='webkit'?webkit.launch():chromium.launch({channel:'chrome'}))
    for(const n of (process.argv[4]?[Number(process.argv[4])]:[33,2])) await trial(base,browser,dir,files.slice(0,n),cli)
  } finally {await browser?.close();await fs.rm(dir,{recursive:true,force:true})}
}).catch(e=>{console.error(e.message.slice(0,340),e.stack.split('\n').filter(l=>l.includes('stale.cjs')).slice(0,2));process.exitCode=1})
