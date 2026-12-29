// Check a local Siril import, failed replacement and exported pixels.
// The only inputs here are the generated signed pattern and short scripts.
const {chromium,webkit}=require('playwright')
const {execFileSync}=require('node:child_process')
const fs=require('node:fs/promises')
const os=require('node:os')
const path=require('node:path')
const assert=require('node:assert/strict')
const withSite=require('./site.cjs')

const cli=path.resolve(process.argv[2])
const pattern=()=>{
  const header=['SIMPLE  = T','BITPIX  = -32','NAXIS   = 2','NAXIS1  = 77','NAXIS2  = 53','END']
  const values=Buffer.alloc(Math.ceil(77*53*4/2880)*2880)
  for(let i=0;i<77*53;i++) values.writeFloatBE(((i*97)%271-63)/128,4*i)
  return Buffer.concat([Buffer.from(header.map(s=>s.padEnd(80)).join('').padEnd(2880)),values])
}
const script=Buffer.from('requires 1.4.6\nset32bits\nrotate 90 -nocrop\nneg\nthresh 123 57899\n')
const file=(name,buffer)=>({name,buffer,mimeType:name.endsWith('fit')?'application/fits':'text/plain'})

async function exercise(base,mobile,expected) {
  const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
  const size=mobile?{width:390,height:844}:{width:1170,height:800}
  try {
    const page=await browser.newPage({viewport:size,isMobile:mobile,hasTouch:mobile,acceptDownloads:true})
    page.setDefaultTimeout(9000)
    const issues=[]
    page.on('pageerror',()=>issues.push('page error'))
    await page.route('**/*',route=>{
      const req=route.request(),u=new URL(req.url())
      if(req.method()==='GET' && (u.origin===new URL(base).origin || ['blob:','data:'].includes(u.protocol))) return route.continue()
      issues.push('unexpected request')
      return route.abort()
    })
    const by=id=>page.locator('#'+id)
    const press=locator=>mobile?locator.tap():locator.click()
    const hit=id=>press(by(id))
    const pick=async (button,input)=>{
      const [chooser]=await Promise.all([page.waitForEvent('filechooser'),hit(button)])
      await chooser.setFiles(input)
    }
    const canvas=async w=>{
      await page.waitForFunction(width=>document.getElementById('canvas').width===width,w)
      await by('cancel').waitFor({state:'hidden'})
    }
    const download=async button=>{
      const [item]=await Promise.all([page.waitForEvent('download'),hit(button)])
      assert.equal(await item.failure(),null)
      return fs.readFile(await item.path())
    }
    await page.goto(base+'/app/')
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
    await pick('open',file('source.fit',pattern()))
    await canvas(77)
    await hit('tab-process')
    await press(page.locator('summary').filter({hasText:/^Recipe$/}))
    await pick('load',file('turn.ssf',script))
    await canvas(53)
    const saved=await download('save')
    assert.match(saved.toString(),/rotate=270\ninvert\nthreshlo=123\nthreshhi=57899/)
    await pick('load',file('bad.ssf',Buffer.from('neg\nload other.fit')))
    await by('status').filter({hasText:/Unsupported Siril/}).waitFor()
    assert.deepEqual(await download('save'),saved)
    await page.setViewportSize(mobile?{width:844,height:390}:{width:760,height:590})
    await hit('undo')
    await canvas(77)
    await hit('redo')
    await canvas(53)
    await hit('export')
    await by('source').selectOption('pipeline')
    await by('filename').fill('turned')
    const result=await download('download')
    assert.ok(result.equals(expected),'Processed FITS must match the native command')
    await page.reload()
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
    await pick('open',file('turned.fit',result))
    await canvas(53)
    assert.equal(await by('canvas').evaluate(el=>el.height),77)
    assert.deepEqual(issues,[])
    console.log(mobile?'WebKit touch':'Chrome','import, failed replacement, undo, redo and exact reopen',result.length)
  } finally {await browser.close()}
}

withSite(async base=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'bm-ssf-'))
  try {
    await fs.writeFile(path.join(dir,'source.fit'),pattern())
    await fs.writeFile(path.join(dir,'turn.ssf'),script)
    execFileSync(cli,['process','source.fit','expected.fit','@turn.ssf'],{cwd:dir,timeout:10000})
    const expected=await fs.readFile(path.join(dir,'expected.fit'))
    for(const mobile of [false,true]) await exercise(base,mobile,expected)
  } finally {await fs.rm(dir,{recursive:true,force:true})}
}).catch(e=>{console.error(e);process.exitCode=1})
