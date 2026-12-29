// End-to-end pixel-source contract. Construct and read FITS independently
// of Blood. Decode RGB PNG rows explicitly, including the 16-bit low bytes.
const {chromium,webkit}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const path=require('node:path')
const {inflateSync}=require('node:zlib')
const withSite=require('./site.cjs')
const out=process.env.BLOODMOON_CAPTURES
const before=process.env.BLOODMOON_BASELINE==='1'
const samples=[-2,-1,0,1,2,3,4,0, 0,1,2,3,-2,4,1,-1, 4,3,2,1,0,-1,-2,2]
const flipped=samples.map((_,i)=>samples[(i&~3)+3-i%4])
const tone=gain=>flipped.map(x=>gain*(x+2)/6)

function input(){
  const cards=['SIMPLE  =                    T','BITPIX  =                  -32','NAXIS   =                    3',
    'NAXIS1  =                    4','NAXIS2  =                    2','NAXIS3  =                    3',
    "OBJECT  = 'RGB_RANGE'","FILTER  = 'TEST'","DATE-OBS= '2026-03-19T23:59:58'",'END']
  const result=Buffer.alloc(5760)
  result.write(cards.map(c=>c.padEnd(80)).join('').padEnd(2880))
  samples.forEach((v,i)=>result.writeFloatBE(v,2880+4*i))
  return result
}
function fits(data,expected,tolerance=0){
  const header=data.subarray(0,2880).toString('ascii')
  assert.match(header,/BITPIX  =\s+-32/)
  for(const [k,n] of [[1,4],[2,2],[3,3]])assert.match(header,new RegExp('NAXIS'+k+'  =\\s+'+n))
  for(const card of ["OBJECT  = 'RGB_RANGE'","FILTER  = 'TEST'","DATE-OBS= '2026-03-19T23:59:58'"])assert.ok(header.includes(card),card)
  const values=expected.map((_,i)=>data.readFloatBE(2880+i*4))
  expected.forEach((v,i)=>assert.ok(Math.abs(values[i]-v)<=tolerance,i+' got '+values[i]+' expected '+v))
  if(tolerance===0)assert.equal(Math.min(...values),-2)
  if(tolerance===0)assert.equal(Math.max(...values),4)
}
function tiff(data,expected){
  assert.equal(data.toString('ascii',0,2),'II')
  assert.equal(data.readUInt16LE(2),42)
  const dir=data.readUInt32LE(4), tags=new Map()
  for(let i=0;i<data.readUInt16LE(dir);i++){
    const entry=dir+2+12*i,tag=data.readUInt16LE(entry),width=data.readUInt16LE(entry+2)===3?2:4
    const n=data.readUInt32LE(entry+4),start=width*n<=4?entry+8:data.readUInt32LE(entry+8)
    tags.set(tag,Array.from({length:n},(_,k)=>data.readUIntLE(start+k*width,width)))
  }
  for(const [tag,value] of [[256,4],[257,2],[259,1],[262,2],[277,3],[279,96],[284,1]]){
    assert.deepEqual(tags.get(tag),[value])
  }
  assert.deepEqual(tags.get(258),[32,32,32])
  assert.deepEqual(tags.get(339),[3,3,3])
  for(let i=0;i<8;i++)for(let c=0;c<3;c++){
    const got=data.readFloatLE(tags.get(273)[0]+4*(i*3+c))
    assert.equal(got,expected[c*8+i])
  }
}
function png(data,expected){
  assert.equal(data.readUInt32BE(),0x89504e47)
  assert.deepEqual([data.readUInt32BE(16),data.readUInt32BE(20),data[24],data[25],data[28]],[4,2,16,2,0])
  const blocks=[]
  for(let k=8;k<data.length;){
    const n=data.readUInt32BE(k)
    if(data.toString('ascii',k+4,k+8)==='IDAT')blocks.push(data.subarray(k+8,k+8+n))
    k+=12+n
  }
  const raw=inflateSync(Buffer.concat(blocks))
  assert.equal(raw.length,50)
  const row=Buffer.alloc(48)
  for(let y=0;y<2;y++){
    const filter=raw[25*y]
    assert.ok(filter<=4)
    for(let i=0;i<24;i++){
      const n=24*y+i
      const a=i>=6?row[n-6]:0,b=y?row[n-24]:0,c=y&&i>=6?row[n-30]:0
      const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c)
      const paeth=pa<=pb&&pa<=pc?a:pb<=pc?b:c
      row[n]=raw[25*y+1+i]+[0,a,b,Math.floor((a+b)/2),paeth][filter]
    }
  }
  for(let pixel=0;pixel<8;pixel++)for(let c=0;c<3;c++){
    const v=row.readUInt16BE((pixel*3+c)*2)
    assert.ok(Math.abs(v-expected[c*8+pixel]*65535)<=1,'PNG '+pixel+' '+c+' '+v)
  }
}
async function trial(page,url,w,h){
  page.setDefaultTimeout(7500)
  const get=id=>page.locator('#'+id)
  const click=id=>get(id).click()
  const ready=()=>get('cancel').waitFor({state:'hidden'})
  const capture=async name=>{
    if(out)await page.screenshot({path:path.join(out,'export-'+name+'-'+w+'x'+h+'.png')})
  }
  await page.goto(url+'/app/')
  await page.locator('#export:enabled').waitFor()
  await click('export')
  await capture('sample')
  await page.keyboard.press('Escape')
  const name='observation-'.repeat(7)+'test.fits'
  await get('pick').setInputFiles({name,mimeType:'application/fits',buffer:input()})
  await ready()
  await page.waitForFunction(n=>document.getElementById('title').textContent.includes(n),name)
  assert.equal(await get('screen').getAttribute('aria-pressed'),'true')
  await click('tab-process')
  await click('mirror')
  await ready()
  await click('tab-light')
  await get('number-2').fill('-1')
  await get('number-2').press('Enter')
  await ready()
  if(await get('screen').getAttribute('aria-pressed')!=='true')await click('screen')
  await ready()
  const sources=[
    ['original','Input samples',/Before processing/,/float.*range/i,'4'],
    ['pipeline','Processed master',/Before Light/,/float.*range/i,'4'],
    ['toned','Edited image',/Includes Light/,/clip|limited/i,'4'],
    ['edited','Edited image',/Includes Light/,/clip|limited/i,'2'],
    ['screen','Preview stretch',/automatic stretch/i,/clip|limited/i,'2'],
    ['recipe','Recipe',/settings/i,/no pixels/i,'0']
  ]
  for(const [source,title,description,warning,format] of sources){
    await click('export')
    await get('source').selectOption(source)
    assert.equal(await get('format').inputValue(),format)
    if(source==='original'||source==='screen')await capture(source)
    if(before){await page.keyboard.press('Escape');continue}
    for(const id of ['source','format','filename','download','close-output']){
      const box=await get(id).boundingBox()
      assert(box&&box.height>=44&&box.width>=44,id+' target '+JSON.stringify(box))
    }
    const summary=await get('exportSummary').innerText()
    assert.ok(summary.includes(title),summary)
    assert.match(summary,description)
    assert.match(summary,warning)
    for(const id of ['download','exportSummary','close-output']){
      const r=await get(id).boundingBox()
      assert(r&&r.x>=0&&r.y>=0&&r.x+r.width<=w+1&&r.y+r.height<=h+1,id+' outside '+w+'x'+h)
      assert(await get(id).evaluate(el=>el.scrollHeight<=el.clientHeight+1&&el.scrollWidth<=el.clientWidth+1),id+' clipped')
    }
    const [download]=await Promise.all([page.waitForEvent('download'),click('download')])
    const data=await fs.readFile(await download.path())
    if(source==='original')fits(data,samples)
    if(source==='pipeline')fits(data,flipped)
    if(source==='toned')fits(data,tone(.5),1e-6)
    if(source==='edited')png(data,tone(.5))
    if(source==='screen')png(data,tone(1))
    if(source==='recipe'){
      assert.match(data.toString(),/mirror\ndevelop=/)
      assert.doesNotMatch(data.toString(),/\nauto\b/)
    }
    assert.equal(await get('screen').getAttribute('aria-pressed'),'true')
  }
  if(before)return
  await click('screen')
  await ready()
  await get('export').focus()
  await page.keyboard.press('Enter')
  await get('source').selectOption('screen')
  assert.match(await get('exportSummary').innerText(),/automatic stretch/i)
  const [copy]=await Promise.all([page.waitForEvent('download'),click('download')])
  png(await fs.readFile(await copy.path()),tone(1))
  await get('export').focus()
  await page.keyboard.press('Enter')
  await get('format').selectOption('3')
  await capture('jpeg')
  await page.keyboard.press('Escape')
  assert.equal(await page.evaluate(()=>document.activeElement.id),'export')
  assert.equal(await get('screen').getAttribute('aria-pressed'),'false')
  assert.equal(await get('number-2').inputValue().then(Number),-1)
  await click('undo')
  await ready()
  await click('redo')
  await ready()
  assert.equal(await get('number-2').inputValue().then(Number),-1)
  await click('tab-process')
  await get('toggle-0').uncheck()
  await ready()
  await click('export')
  await get('source').selectOption('pipeline')
  await get('format').selectOption('5')
  assert.match(await get('exportSummary').innerText(),/Processed master.*TIFF/)
  const [unmirrored]=await Promise.all([page.waitForEvent('download'),click('download')])
  tiff(await fs.readFile(await unmirrored.path()),samples)
  await click('export')
  await get('source').selectOption('recipe')
  const [muted]=await Promise.all([page.waitForEvent('download'),click('download')])
  assert.match((await fs.readFile(await muted.path())).toString(),/#~ mirror\ndevelop=/)
  await get('toggle-0').check()
  await ready()
  await click('tab-light')
  await click('export')
  await get('source').selectOption('pipeline')
  await get('format').selectOption('5')
  const [mirrored]=await Promise.all([page.waitForEvent('download'),click('download')])
  tiff(await fs.readFile(await mirrored.path()),flipped)
  // A failed replacement must leave the edited document available, even
  // when the user explicitly accepted the pending replacement.
  const failedName='interrupted-023.fit'
  const broken=()=>get('pick').setInputFiles({name:failedName,mimeType:'application/fits',buffer:input().subarray(0,2887)})
  const preview=()=>get('canvas').evaluate(el=>el.toDataURL())
  const good=await preview()
  await broken()
  await get('confirm').waitFor()
  assert.equal(await page.evaluate(()=>document.activeElement.id),'keep')
  await page.keyboard.press('Escape')
  assert.equal(await preview(),good)
  assert.ok(await get('confirm').isHidden())
  await broken()
  await click('replace')
  await page.locator('#status.error').waitFor()
  await capture('failure')
  const error=await get('status').innerText()
  assert(error.includes(failedName),error)
  assert.match(error,/incomplete|truncated/i)
  assert.match(error,/choose|reopen|try|check/i)
  assert(await get('status').evaluate(el=>el.scrollHeight<=el.clientHeight+1))
  assert.equal(await preview(),good)
  assert.equal(await get('number-2').inputValue().then(Number),-1)
  await click('export')
  const [recovered]=await Promise.all([page.waitForEvent('download'),click('download')])
  png(await fs.readFile(await recovered.path()),tone(.5))
  await get('pick').setInputFiles({name:failedName,mimeType:'application/fits',buffer:input()})
  await click('replace')
  await page.waitForFunction(n=>document.getElementById('title').textContent===n,failedName)
  assert.equal(await get('number-2').inputValue().then(Number),0)
  assert.equal(await get('screen').getAttribute('aria-pressed'),'true')
  console.log('FITS, metadata, PNG, TIFF, bypass, recipe, stretch off, Escape, redo, failed replacement and retry',w,h)
}
withSite(async base=>{
  if(out)await fs.mkdir(out)
  for(const [engine,sizes] of [[chromium,[[1280,800],[760,590],[640,400]]],[webkit,[[390,844],[320,568],[844,390],[568,272]]]]){
    const mobile=engine===webkit
    const host=await engine.launch(mobile?{}:{channel:'chrome'})
    try{
      for(const [w,h] of sizes){
        const page=await host.newPage({viewport:{width:w,height:h},isMobile:mobile,hasTouch:mobile})
        try{await trial(page,base,w,h)}finally{await page.close()}
      }
    }finally{await host.close()}
  }
}).catch(e=>{console.error(e);process.exitCode=1})
