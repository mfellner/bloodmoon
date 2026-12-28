// Reuse a development field from tests/omega.py. Nothing is uploaded.
const assert=require('node:assert/strict')
const {readFile}=require('node:fs/promises')
const {join}=require('node:path')
const {createHash}=require('node:crypto')
const {chromium,webkit}=require('playwright')
const withSite=require('./site.cjs')
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')

async function test(page,base,mobile) {
  const root=join(process.argv[2],'development','ibcj01ttq')
  const table=await readFile(join(root,'ties.csv'),'utf8')
  const expected=JSON.parse(await readFile(join(root,'report.json'),'utf8'))
  assert.equal(hash(table),expected.csv_sha256)
  assert.ok(table.length>4096)
  const file=join(root,'input.fit')
  assert.equal(hash(await readFile(file)),expected.input_sha256)
  const by=id=>page.locator('#'+id)
  const press=el=>mobile?el.tap():el.click()
  const tap=id=>press(by(id))
  const ready=async()=>{
    await page.goto(base+'/app/')
    await page.waitForFunction(()=>document.getElementById('status').textContent==='Ready')
    const [picker]=await Promise.all([page.waitForEvent('filechooser'),tap('open')])
    await picker.setFiles(file)
    await page.waitForFunction(()=>document.getElementById('canvas').width===1014)
    await by('cancel').waitFor({state:'hidden'})
  }
  const fitted=async()=>{
    await page.waitForFunction(()=>document.getElementById('solution').textContent.includes('Matched 48 stars'))
    await by('cancel').waitFor({state:'hidden'})
    assert.ok((await by('solution').textContent()).includes('Check RMS'))
  }
  const fit=async text=>{
    await by('sipFile').setInputFiles({name:'ties.csv',mimeType:'text/csv',buffer:Buffer.from(text)})
  }
  const download=async button=>{
    const [item]=await Promise.all([page.waitForEvent('download'),tap(button)])
    return readFile(await item.path())
  }
  const exportResult=async()=>{
    await tap('export')
    await by('source').selectOption('pipeline')
    await by('filename').fill('omega-solved')
    const bytes=await download('download')
    assert.equal(hash(bytes),expected.output_sha256)
  }
  page.setDefaultTimeout(15000)
  try {
    await ready()
    await tap('tab-measure')
    await press(page.getByText('Identify field & catalog photometry',{exact:true}))
    await fit(table)
    await fitted()
    const detail=await by('solution').textContent()
    console.log(mobile?'WebKit':'Chrome',detail)
    const lines=table.split('\n'), p=lines[4].split(',')
    p[0]=String(Number(p[0])+9)
    lines[4]=p.join(',')
    await fit(lines.join('\n'))
    await page.waitForFunction(()=>document.getElementById('status').classList.contains('error'))
    assert.equal(await by('solution').textContent(),detail)
    await tap('undo')
    await page.waitForFunction(()=>!document.getElementById('redo').disabled)
    await tap('redo')
    await fitted()
    await press(page.getByText('Edit history',{exact:true}))
    const edits=await download('saveEdits')
    assert.ok(JSON.parse(edits).flat().some(x=>x.startsWith('fitsip=')&&x.length>4096))
    await exportResult()
    await ready()
    await by('editsFile').setInputFiles({name:'omega.bmedits',mimeType:'application/json',buffer:edits})
    await fitted()
    await exportResult()
    console.log('Damaged check, Undo, Redo, FITS and history restore passed')
  }catch(e) {
    console.error('Editor status',await by('status').textContent(),await by('status').getAttribute('class'))
    throw e
  }
}

withSite(async base=>{
  for(const mobile of [false,true]) {
    const browser=mobile?await webkit.launch():await chromium.launch({channel:'chrome'})
    try {
      const viewport=mobile?{width:390,height:844}:{width:1440,height:900}
      const page=await browser.newPage({viewport,isMobile:mobile,hasTouch:mobile})
      await test(page,base,mobile)
    }finally{await browser.close()}
  }
}).catch(e=>{console.error(e);process.exitCode=1})
