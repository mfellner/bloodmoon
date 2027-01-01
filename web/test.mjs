import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {existsSync} from 'node:fs'
import {readFile, readdir} from 'node:fs/promises'
import {execute} from '../build/site/host/task.mjs'
const html = await readFile('build/site/index.html','utf8')
const version = (await readFile('src/main.blood','utf8')).match(/^priv const VERSION: str = "(\d+\.\d+\.\d+)"$/m)[1]
const commit = existsSync('.git') ? execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim() : ''
for (const path of ['index.html','app/index.html','docs/index.html']) {
  const markup = await readFile('build/site/'+path,'utf8')
  assert.ok(markup.includes('v'+version+' · '+(commit.slice(0,8)||'source')),path+' version')
  if (commit) assert.ok(markup.includes('href="https://github.com/mfellner/bloodmoon/commit/'+commit+'"'),path+' revision')
}
assert.ok(!/<script|\.wasm/i.test(html), 'The landing page must stay static')
assert.match(html,/href="\/app\/"/)
assert.match(html,/href="\/docs\/"/)
for (const path of ['app/index.html','docs/index.html','cover-mobile.jpg','banner.png','moon.png','editor.wasm','host/dom.mjs','host/task.mjs','style.css','guide.css']) {
  assert.ok((await readFile('build/site/'+path)).length > 0)
}
const modules = process.argv.includes('--published') ? 'build/published/' : 'build/site/'
const engine = process.argv.includes('--unlinked') ? 'build/web/engine.wasm' : modules+'engine.wasm'
const wasm = await WebAssembly.compile(await readFile(engine))
assert.deepEqual(WebAssembly.Module.imports(wasm), [])
// Only the reusable browser host ships script modules.
const paths = await readdir('build/site',{recursive:true})
assert.deepEqual(paths.filter(p=>/\.[cm]?js$/.test(p)).sort(),['host/dom.mjs','host/task.mjs'])
const page = await readFile('build/site/app/index.html','utf8')
assert.match(page,/data-module="\/editor.wasm\?v=\d+"/)
assert.match(page,/id="emptySampleStack"/)
assert.match(page,/Open Orion stack · 4 frames/)
assert.match(page,/id="historyUndo"/)
assert.match(page,/id="sidebarExtra"/)
assert.match(page,/id="sidebarToggle"/)
assert.match(page,/id="reviewSidebarHandle"/)
assert.equal((page.match(/id="sidebarHandle"/g) ?? []).length,1)
assert.match(page,/class="guide" href="\/docs\/"[^>]*>User guide</)
assert.doesNotMatch(page,/class="footlinks"/)
assert.match(page,/src="\/host\/dom.mjs\?v=\d+"/)
assert.doesNotMatch(page,/\son\w+=/i)
const style = await readFile('build/site/style.css','utf8')
assert.match(style,/html,body\{height:100%;overflow:hidden\}/)
assert.match(style,/clamp\(280px,var\(--sidebar,360px\),calc\(100vw - 320px\)\)/)
assert.match(style,/#viewport\{[^}]*overflow:clip[^}]*contain:layout paint/)
assert.match(style,/\.samples button\{[^}]*overflow-wrap:anywhere/)
assert.match(await readFile('build/site/host/dom.mjs','utf8'),/reportResize/)
const run = async (files, mode, recipe = '', pixels = 6, options = 'mean,off') => {
  const capacity = mode === 0 || mode === 6 ? 0 : mode === 1 ? 4*pixels : 12*pixels + 8388608
  const {message,bytes} = await execute(wasm,{files,symbol:'bm_run',argument:options+'\n'+recipe,
    a:mode,b:93,header:8192,capacity})
  const [meta,hist] = message.split('\n')
  if (mode === 1) assert.equal(JSON.parse(hist).length,384)
  return {meta:JSON.parse(meta),bytes}
}
const sample = new Blob([await readFile('build/site/orion.jpg')])
const {meta} = await run([sample], 0)
console.log('Orion', meta)
assert.deepEqual(meta.slice(0, 3), [1280,1280,3])
const ppm = x => new Blob(['P6\n3 2\n255\n', Uint8Array.from({length:18}, (_, i) => x+i)])
const a = ppm(10)
const rawFrames = [a,ppm(12),ppm(14),ppm(120)]
const fitsFrames = await Promise.all(rawFrames.map(async file=> new Blob([(await run([file],4)).bytes])))
for (const mode of ['mean','median','sigma','trim','rejection','sum','min','max']) {
  const full = await run(rawFrames,4,'',6,mode+',off')
  const tiled = await run(fitsFrames,4,'',6,mode+',off')
  assert.deepEqual(tiled.bytes,full.bytes,mode+' tiled FITS')
}
await assert.rejects(run([fitsFrames[0].slice(0,2882),fitsFrames[1]],4,'',6,'sigma,off'))
// Three row descriptors from a CFITSIO RICE_1 fixture, including a signed
// wrap, a constant row, and a final block shorter than 32 samples.
const fzHeader = entries => {
  const cards = Object.entries(entries).map(([k,v])=>
    (k.padEnd(8)+'= '+String(v).padStart(20)).padEnd(80))
  return Buffer.from((cards.join('')+'END').padEnd(2880))
}
// A 90-degree turn maps the old vertical axis to negative horizontal.
// Check the FITS bytes from each WebAssembly module, including the deployed one.
{
  const header = fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:6,NAXIS2:5,
    CTYPE1:"'RA---TAN-SIP'",CTYPE2:"'DEC--TAN-SIP'",CRVAL1:359.9,CRVAL2:46,
    CRPIX1:1.75,CRPIX2:5,CD1_1:-0.003,CD1_2:0.002,CD2_1:0.001,CD2_2:0.004,
    A_ORDER:2,B_ORDER:3,A_1_1:0.0001,B_0_3:-0.00001})
  const data = Buffer.alloc(2880)
  for(let i=0;i<30;i++) data.writeFloatBE(i-12,4*i)
  const raw = new Blob([header,data])
  const rotated = Buffer.from((await run([raw],4,'crop=2,1,4,3\nrotate=90',30)).bytes)
  const cards=rotated.subarray(0,2880).toString().match(/.{80}/g)
  const fields=Object.fromEntries(cards.map(c=>[c.slice(0,8).trim(),c.slice(10).trim()]))
  for(const [key,value] of Object.entries({NAXIS1:3,NAXIS2:4,CRPIX1:0,CRPIX2:-0.25,
      CD1_1:-0.002,CD1_2:-0.003,CD2_1:-0.004,CD2_2:0.001,
      A_ORDER:3,B_ORDER:2,B_1_1:-0.0001,A_3_0:-0.00001})) {
    assert.equal(+fields[key],value,key)
  }
  assert.equal(fields.A_1_1,undefined)
  const expected=[8,2,-4,9,3,-3,10,4,-2,11,5,-1]
  assert.deepEqual(expected.map((_,i)=>rotated.readFloatBE(2880+4*i)),expected)
}
const fzPrimary = fzHeader({SIMPLE:'T',BITPIX:8,NAXIS:0,EXTEND:'T'})
const fzMeta = {XTENSION:"'BINTABLE'",BITPIX:8,NAXIS:2,NAXIS1:8,NAXIS2:3,
  PCOUNT:29,GCOUNT:1,TFIELDS:1,TTYPE1:"'COMPRESSED_DATA'",TFORM1:"'1PB(19)'",
  ZIMAGE:'T',ZBITPIX:16,ZNAXIS:2,ZNAXIS1:8,ZNAXIS2:3,ZTILE1:8,ZTILE2:1,ZCMPTYPE:"'RICE_1'",
  ZNAME1:"'BLOCKSIZE'",ZVAL1:32,ZNAME2:"'BYTEPIX'",ZVAL2:2,
  OBSTYPE:"'SKYFLAT'",CCDSUM:"'1 1'",CCDSTEMP:5,OBJECT:"'Field'",BZERO:32768}
const fzTable = Buffer.alloc(2880)
;[7,0,3,7,19,10].forEach((v,i)=>fzTable.writeUInt32BE(v,i*4))
Buffer.from('000039bb398e308000007ffff0000ffffffffffffffffffffffffffff0','hex').copy(fzTable,24)
const fz = new Blob([fzPrimary,fzHeader(fzMeta),fzTable])
const unpacked = await run([fz],4,'',24)
const science = Buffer.from(unpacked.bytes)
assert.match(science.subarray(0,2880).toString(),/OBJECT\s*=\s+'Field'/)
assert.doesNotMatch(science.subarray(0,2880).toString(),/ZIMAGE|TTYPE1|BZERO/)
const stored = [0,1,-1,2,-2,3,-3,4,...Array(8).fill(-32768),...Array(4).fill([32767,-1]).flat()]
for (const [i,v] of stored.entries()) assert.equal(science.readFloatBE(2880+4*i),32768+v)
const mixed = await run([fz,new Blob([science])],4,'',24)
assert.deepEqual(Buffer.from(mixed.bytes).subarray(2880),science.subarray(2880))
// CFITSIO Rice1 bytes for 8-pixel rows of signed int32, including
// the stored pedestal and a raw 32-bit block. Compare physical samples.
const wideMeta = {...fzMeta,ZBITPIX:32,ZVAL2:4,PCOUNT:51,TFORM1:"'1PB(37)'",BZERO:0}
const wideRows=Buffer.alloc(2880)
;[9,0,5,9,37,14].forEach((v,i)=>wideRows.writeUInt32BE(v,i*4))
Buffer.from('000000001cdd9cc718ffff80000000000000d00000000400000007fffffffc000000000000000400000007fffffffc00000000','hex').copy(wideRows,24)
const wideFile=(meta=wideMeta,rows=wideRows)=>new Blob([fzPrimary,fzHeader(meta),rows])
const rice32=wideFile()
const wideOutput=Buffer.from((await run([rice32],4,'',24)).bytes)
const wideStored=[0,1,-1,2,-2,3,-3,4,...Array(8).fill(-32768),...[0,1073741824,-1073741824,0,0,1073741824,-1073741824,0]]
assert.deepEqual(wideStored.map((_,i)=>wideOutput.readFloatBE(2880+4*i)),wideStored)
const invalidWide=Buffer.from(wideRows)
invalidWide[28]=0xf8
await assert.rejects(run([wideFile(wideMeta,invalidWide)],0))
await assert.rejects(run([wideFile({...wideMeta,ZVAL2:2})],0))
const inexact=Buffer.from(wideRows)
inexact.writeInt32BE(16777217,33)
await assert.rejects(run([wideFile(wideMeta,inexact)],0),/precision/)
// This path must never materialize the complete input list. The wrappers
// deliberately expose only size and range reads, as a file picker would.
{
  const read = []
  const updates = []
  const parts = file=>({size:file.size,slice(start,end) {
    assert.ok(start>=0 && start<end && end<=file.size)
    read.push(end-start)
    return file.slice(start,end)
  }})
  const keys=new WeakMap()
  const changed=/changed after review/i
  async function key(file) {
    if(!keys.has(file)) keys.set(file,execute(wasm,{files:[file],symbol:'bm_run',
      argument:'source-key',a:0,b:0,header:8192,capacity:0}).then(result=>result.message))
    return keys.get(file)
  }
  async function streamed(files,settings='mean,off',pixels=24,reviewed=files,a=4) {
    const wanted=(await Promise.all(reviewed.map(key))).join('')
    return execute(wasm,{files:files.map(parts),symbol:'bm_ranges',argument:settings+'\nverify='+wanted,
      ranges:16777216,a,b:93,header:8192,capacity:4*pixels+16384},v=>updates.push(v))
  }
  async function cropped(file,width,height,indices) {
    const digest=await key(file)
    const result=await execute(wasm,{files:[parts(file),parts(file)],symbol:'bm_ranges',
      argument:'mean,off\ntrimsec=1,0,1,0\nverify='+digest.repeat(2),
      ranges:16777216,stream:268435456,a:14,b:93,header:8192,capacity:1048576})
    assert.deepEqual(JSON.parse(result.message).slice(0,3),[width,height,1])
    const full=Buffer.from((await run([file],4,'',24)).bytes)
    const actual=Buffer.from(await result.bytes.arrayBuffer())
    for(const [k,i] of indices.entries())assert.equal(actual.readUInt32BE(2880+4*k),full.readUInt32BE(2880+4*i))
  }
  await cropped(new Blob([fzPrimary,fzHeader({...fzMeta,TRIMSEC:"'[2:7,2:3]'"}),fzTable]),
    4,2,[10,11,12,13,18,19,20,21])
  // Three dithered rows. Wrap from the last seed index to the first.
  // A partial descriptor or an unexpected GZIP tile must invalidate the stack.
  {
    const header=fzHeader({XTENSION:"'BINTABLE'",BITPIX:8,NAXIS:2,NAXIS1:32,NAXIS2:3,
      PCOUNT:15,GCOUNT:1,TFIELDS:4,TTYPE1:"'COMPRESSED_DATA'",TFORM1:"'1PB(5)'",
      TTYPE2:"'GZIP_COMPRESSED_DATA'",TFORM2:"'1PB(0)'",TTYPE3:"'ZSCALE'",TFORM3:"'1D'",
      TTYPE4:"'ZZERO'",TFORM4:"'1D'",ZIMAGE:'T',ZBITPIX:-32,ZNAXIS:2,ZNAXIS1:5,ZNAXIS2:3,
      ZCMPTYPE:"'RICE_1'",ZQUANTIZ:"'SUBTRACTIVE_DITHER_1'",ZDITHER0:10000})
    const t=Buffer.alloc(2880)
    for(let i=0;i<3;i++){
      t.writeUInt32BE(5,i*32)
      t.writeUInt32BE(i*5,i*32+4)
      t.writeDoubleBE(0.25,i*32+16)
      t.writeDoubleBE(-2.125,i*32+24)
      t.writeInt32BE(i-5,96+i*5)
    }
    const source=()=>new Blob([fzPrimary,header,t])
    const file=source()
    const result=Buffer.from((await run([file],4,'',15)).bytes)
    const expected=[-3.3668830394744873,-3.451662540435791,-3.341289520263672,-3.302879810333252,-3.499779224395752,
      -3.000001907348633,-3.032884359359741,-3.188901424407959,-3.1146626472473145,-3.1331918239593506,
      -2.8734941482543945,-2.8165361881256104,-2.7726831436157227,-2.98694109916687,-2.768437385559082]
    assert.deepEqual(expected.map((_,i)=>result.readFloatBE(2880+4*i)),expected)
    const pair=[file,file]
    const streamedResult=await streamed(pair,'mean,off',15)
    const memoryResult=await run(pair,4,'',15)
    assert.deepEqual(Buffer.from(streamedResult.bytes),Buffer.from(memoryResult.bytes))
    assert.deepEqual(Buffer.from(memoryResult.bytes).subarray(2880),result.subarray(2880))
    const section=Buffer.from(header.toString().replace('END',"TRIMSEC =           '[1:5,2:3]'".padEnd(80)+'END').slice(0,2880))
    await cropped(new Blob([fzPrimary,section,t]),3,2,[6,7,8,11,12,13])
    t.writeUInt32BE(1,72)
    await assert.rejects(run([source()],4,'',15))
    await assert.rejects(streamed([file,source()],'mean,off',15))
    read.length=0
    updates.length=0
  }
  // Subexposures are summed over the same total integration time.
  // Remove one bias per read, and one thermal exposure overall.
  {
    const exposure=(reads,first,second,extra={})=>{
      const header=fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:2,NAXIS2:1,INSTRUME:"'camera'",
        'DATE-OBS':"'2026-03-11T23:59:59'",EXPTIME:300,GAIN:0.78,CCDSTEMP:1,CCDSUM:"'1 1'",
        OBJECT:"'sky'",FILTER:"'zs'",CONFMODE:"'central30x30'",NSUBREAD:reads,SUBREAD:reads>1?'T':'F',...extra})
      const data=Buffer.alloc(2880)
      data.writeFloatBE(first,0)
      data.writeFloatBE(second,4)
      return new Blob([header,data])
    }
    const a=exposure(5,19,7), b=exposure(2,13,-2,{'DATE-OBS':"'2026-03-12T00:05:00'"})
    const bias=exposure(1,2,3), dark=exposure(1,5,7), same=exposure(5,13,19)
    const single=exposure(1,3,6)
    const mixed=[a,b,bias,exposure(3,6,9),dark,same,single,exposure(3,7,12)]
    const compare=async(files,settings,expected)=>{
      const result=await run(files,4,'',2,settings)
      assert.deepEqual((await streamed(files,settings,2)).bytes,result.bytes)
      const view=new DataView(result.bytes)
      assert.deepEqual([view.getFloat32(2880),view.getFloat32(2884)],expected)
      return new Blob([result.bytes])
    }
    for (const suffix of ['',',median:median:median:night']) {
      await compare([a,a,bias,dark,single],'mean,off,LLBDF'+suffix,[12,-8])
      await compare([a,a,same],'mean,off,LLD'+suffix,[6,-12])
      for(const rule of ['mean','weighted']) await compare(mixed,rule+',off,LLBBDDFF'+suffix,[12,-8])
    }
    // The second night has a different pedestal and the same calibrated
    // values. Interleave nights to force repeated changes of correction.
    const next=(n,x,y)=>exposure(n,x,y,{'DATE-OBS':"'2026-03-13T04:05:00'"})
    const nights=[a,next(5,29,17),b,next(2,17,2),bias,next(1,4,5),dark,next(1,7,9),single,next(1,5,8)]
    const grouped=',LLLLBBDDFF,median:median:median:night'
    await compare(nights,'weighted,off'+grouped,[12,-8])
    for(const mode of ['weighted','mean']){
      const opts=mode+',track:0.25:0'+grouped
      assert.deepEqual((await streamed(nights,opts,2)).bytes,(await run(nights,4,'',2,opts)).bytes)
    }
    const lateMaster=swap(nights[5],5,altered(Buffer.from(await nights[5].arrayBuffer()),2880))
    const edited=nights.slice()
    edited[5]=lateMaster
    await assert.rejects(streamed(edited,'weighted,off'+grouped,2,nights),changed)
    await compare(nights,'weighted,off'+grouped,[12,-8])
    const reject=async(files,roles)=>{
      const settings='mean,off,'+roles
      await assert.rejects(run(files,4,'',2,settings))
      await assert.rejects(streamed(files,settings,2))
    }
    await reject([a,a,dark],'LLD')
    for (const bad of [{SUBREAD:'F'},{NSUBREAD:0},{NSUBREAD:"'bad'"},{CONFMODE:"'offset'"}]) {
      await reject([a,exposure(5,19,7,bad),bias],'LLB')
    }
    // A saved master dark must have the same behavior when used again.
    for(const mode of ['mean','median']) {
      const master=await compare([same,same],mode+',off',[13,19])
      await compare([a,a,master],'mean,off,LLD',[6,-12])
      const mixedMaster=await compare([same,dark],mode+',off',[9,13])
      await reject([a,a,bias,mixedMaster],'LLBD')
    }
  }
  for(const combination of [[rice32,rice32],[rice32,fz]]) {
    const expected=await run(combination,4,'',24,'mean,off')
    assert.deepEqual((await streamed(combination)).bytes,expected.bytes)
  }
  await assert.rejects(streamed([rice32,wideFile(wideMeta,invalidWide)]))
  await assert.rejects(streamed([rice32,wideFile(wideMeta,inexact)]),/precision/)
  // Identity must survive review, preflight, and later reads. A reader
  // can return different bytes even with the same size, name and date.
  function swap(file,after,other) {
    let count=0
    return {size:file.size,slice:(a,b)=>(++count===after?other:file).slice(a,b)}
  }
  function altered(data,at) {
    const copy=Buffer.from(data)
    copy[at]^=1
    return new Blob([copy])
  }
  const riceBytes=Buffer.from(await fz.arrayBuffer())
  for(const turn of [1,2,3,4]) {
    const fake=swap(fz,turn,altered(riceBytes,turn===4?5760+24:5760))
    await assert.rejects(streamed([fz,fake],'mean,off',24,[fz,fz]),changed)
  }
  await assert.rejects(streamed([fz,fz],'mean,off',24,[fz]))
  await assert.rejects(streamed([fz,fz],'mean,off',24,[fz,fz,fz]))
  const expectedKey=await key(fz)
  for(const a of [4,8,9]){
    const attempt=wanted=>execute(wasm,{files:[fz,fz],symbol:'bm_run',
      argument:(a===4?'mean,off':'similarity')+'\nverify='+wanted,a,b:93,header:8192,capacity:16384})
    for(const bad of ['',expectedKey,expectedKey.repeat(3),'a'.repeat(64)+expectedKey,expectedKey+'b'.repeat(64)])
      await assert.rejects(attempt(bad),changed)
  }
  for(const name of ['mean','median','sigma','trim','rejection','sum','min','max','weighted']) {
    const settings=name+',off'
    const result=await streamed(fitsFrames,settings)
    assert.deepEqual(result.bytes,(await run(fitsFrames,4,'',6,settings)).bytes)
  }
  assert.deepEqual((await streamed([fz,new Blob([science])])).bytes,mixed.bytes)
  await assert.rejects(streamed([fz.slice(0,5762),fz]))
  await assert.rejects(streamed([fz,a]))
  // The range path must use the selected model and reference, with
  // identical calibration before registration. Exercise RGB and Rice separately.
  function points(dx,dy,pattern) {
    const n=96, bytes=Buffer.alloc(n*n*4)
    for (let j=0;j<n*n;j++) bytes.writeFloatBE(10+(j%17)/17,j*4)
    for(const [x,y] of [[15,15],[33,11],[47,40],[19,70],[77,65],[85,23],[6,22],[64,84],[52,16],[47,61]])
      for(let j=-2;j<=2;j++) for(let i=-2;i<=2;i++)
        bytes.writeFloatBE(15+(50+x+y)*Math.exp(-(i*i+j*j)/2),4*((y+j+dy)*n+x+dx+i))
    const cards={SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:n,NAXIS2:n}
    if(pattern)cards.BAYERPAT="'RGGB'"
    return new Blob([fzHeader(cards),bytes])
  }
  function calibration(k,pattern) {
    const bytes=Buffer.alloc(96*96*4)
    for(let i=0;i<96*96;i++) bytes.writeFloatBE(k+i%37/64,4*i)
    const cards={SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:96,NAXIS2:96}
    if(pattern)cards.BAYERPAT="'RGGB'"
    return new Blob([fzHeader(cards),bytes])
  }
  const light=points(0,0), other=points(2,-2), third=points(-2,1)
  const triple=[light,other,third], np=96*96
  for(const opts of ['mean,shift','trim,subpixel','sum,track:0.25:-0.8','rejection,correlation','sigma,similarity','weighted,shift','weighted,track:0.25:-0.8','weighted,similarity']) {
    assert.deepEqual((await streamed(triple,opts,np)).bytes,(await run(triple,4,'',np,opts)).bytes,opts)
  }
  // Three unsolved lights, with less than 45% horizontal overlap
  // between the first and last. The middle light is the only bridge.
  {
    const n=256, area=n*n
    function chain(offset,dark=false){
      const samples=Buffer.alloc(area*4)
      let seed=93851
      const rand=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296)
      for(let y=0;y<area;y++)samples.writeFloatBE(dark?2:10+rand()/10,y*4)
      if(!dark)for(let y=0;y<22;y++)for(let x=0;x<36;x++){
        const px=x*12+4*(rand()-.5)-offset,py=y*12+4*(rand()-.5)
        const peak=70+40*rand()
        if(px<7||py<7||px>n-7||py>n-7)continue
        for(let j=Math.floor(py)-4;j<=Math.floor(py)+4;j++)for(let i=Math.floor(px)-4;i<=Math.floor(px)+4;i++){
          const index=4*(i+n*j)
          samples.writeFloatBE(samples.readFloatBE(index)+peak*Math.exp(-((i-px)**2+(j-py)**2)/2.8),index)
        }
      }
      return new Blob([fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:n,NAXIS2:n}),samples])
    }
    const group=[chain(0),chain(76),chain(153)]
    const baseline=updates.length
    const dark=chain(0,true)
    // An in-memory turn may finish less than one percent. The adapter
    // must still observe forward progress with no new input bytes.
    const still='median,track:0:0'
    const many=await streamed(Array(160).fill(dark),still,area)
    const fractions=updates.slice(baseline).filter(note=>note.startsWith('Stacking · '))
    assert.equal(fractions[0],'Stacking · 0%')
    assert.ok(fractions.length>50 && fractions.length<=100)
    assert.equal(fractions.length,new Set(fractions).size)
    assert.deepEqual(many.bytes,(await streamed([dark,dark],still,area)).bytes)
    for(const [images,roles] of [[group,''],[[dark,...group],',DLLL']]){
      const opt='joint-field'+roles
      const csv=await streamed(images,opt,area,images,8)
      const packed=await execute(wasm,{files:images,symbol:'bm_run',argument:opt,a:8,b:0,header:8192,capacity:16384})
      assert.deepEqual(csv.bytes,packed.bytes)
      assert.match(new TextDecoder().decode(csv.bytes),/^3,linked,1,2,/m)
      for(const method of ['mean','weighted','median']){
        const settings=method+','+opt
        const direct=await run(images,4,'',area,settings)
        assert.deepEqual((await streamed(images,settings,area)).bytes,direct.bytes)
      }
    }
    // Range accumulators must skip the same missing edge samples in
    // input order as the independently buffered reducer.
    const deep=Array.from({length:18},(_,k)=>group[k%3])
    for(const settings of ['mean,joint-field','weighted,joint-field']){
      const packed=await run(deep,4,'',area,settings)
      assert.deepEqual((await streamed(deep,settings,area)).bytes,packed.bytes)
    }
    for(const settings of ['median,joint-field','sigma,joint-field','rejection,joint-field','trim,joint-field','max,joint-field']) {
      const expected=await run(deep,4,'',area,settings)
      const begin=updates.length
      const result=await streamed(deep,settings,area)
      assert.deepEqual(result.bytes,expected.bytes)
      const turns=new Set(updates.slice(begin).filter(v=>v.startsWith('Stacking')))
      assert.ok(turns.size>=3,settings+' did not yield during combination: '+[...turns])
    }
    const messages=updates.slice(baseline)
    for(const stage of ['Finding stars','Matching stars','Checking star identities','Fitting field distortion','Checking alignment','Stacking'])
      assert.ok(messages.some(text=>text.startsWith(stage)),stage)
    await assert.rejects(streamed(group.slice(0,2),'mean,joint-field',area))
    await assert.rejects(streamed([group[0],dark,group[2]],'mean,joint-field',area),/registration=2/)
    await assert.rejects(streamed([group[0],group[2],group[1]],'mean,joint-field',area,group),changed)
  }
  // A deep, clipped group must yield within one ordinary range tile.
  // Keep the two outliers on opposite sides of its 63 tied samples.
  {
    const center=calibration(3)
    const group=[light,other,calibration(-200),...Array(63).fill(center),calibration(900)]
    const expected=await streamed([light,other,center],'mean,off,LLB',np)
    for(const method of ['median','mad']) {
      const plan='mean,off,LL'+'B'.repeat(65)+','+method+':median:median'
      const begin=updates.length
      const result=await streamed(group,plan,np)
      const steps=updates.slice(begin).filter(v=>v.startsWith('Stacking'))
      assert.ok(new Set(steps).size>=(method==='mad'?3:2),steps)
      assert.deepEqual(result.bytes,expected.bytes)
      // The packed fallback accepts 32 files. Use the same distribution.
      const packed=[...group.slice(0,30),group.at(-1)]
      const subset=plan.replace('B'.repeat(65),'B'.repeat(29))
      assert.deepEqual((await run(packed,4,'',np,subset)).bytes,expected.bytes)
      const late=swap(center,4,altered(Buffer.from(await center.arrayBuffer()),center.size-1))
      const changedGroup=group.slice()
      changedGroup[3]=late
      await assert.rejects(streamed(changedGroup,plan,np,group),changed)
      assert.deepEqual((await streamed(group,plan,np)).bytes,expected.bytes)
    }
  }
  const digits=Buffer.from(await light.arrayBuffer())
  for(const turn of [3,4]){
    const late=swap(light,turn,altered(digits,6000))
    await assert.rejects(streamed([late,other,third],'mean,shift',np,triple),changed)
  }
  const report=await streamed(triple,'shift',np,triple,8)
  const expectedReport=await execute(wasm,{files:triple,symbol:'bm_run',argument:'shift',a:8,b:0,header:8192,capacity:16384})
  assert.deepEqual(report.bytes,expectedReport.bytes)
  for(const bayer of [false,true]) {
    const set=[points(2,-2,bayer),calibration(3,bayer),points(0,0,bayer),calibration(45,bayer),calibration(1,bayer)]
    const csvSpec='shift,LDLFB,mean:median:median'
    const checkedCSV=await streamed(set,csvSpec,np,set,8)
    const packedCSV=await execute(wasm,{files:set,symbol:'bm_run',argument:csvSpec,a:8,b:0,header:8192,capacity:16384})
    assert.deepEqual(checkedCSV.bytes,packedCSV.bytes)
    const rows=Buffer.from(checkedCSV.bytes).toString().trim().split('\n')
    assert.equal(rows.length,3)
    assert.match(rows[1],/^1,reference,/)
    assert.match(rows[2],/^2,matched,.*,-2\.0,2\.0,$/)
    for(const bad of ['shift,LDLL','shift,LDLFX','shift,LDLFB,mean:mad:median','off,LDLFB','shift,LLLLL']){
      await assert.rejects(streamed(set,bad,np,set,8))
      await assert.rejects(execute(wasm,{files:set,symbol:'bm_run',argument:bad,a:8,b:0,header:8192,capacity:16384}))
    }
    const alteredDark=swap(set[1],3,altered(await set[1].arrayBuffer(),6000))
    await assert.rejects(streamed([set[0],alteredDark,...set.slice(2)],csvSpec,np,set,8),changed)
    for(const settings of ['weighted,off,LDLFB','weighted,shift,LDLFB',
                            'weighted,similarity,LDLFB','mean,similarity,LDLFB','median,similarity,LDLFB']) {
      const survey=await streamed(set,settings,3*np)
      assert.deepEqual(survey.bytes,(await run(set,4,'',np,settings)).bytes,settings)
    }
    const opts='median,shift,LDLFB'
    const result=await streamed(set,opts,3*np)
    assert.deepEqual(result.bytes,(await run(set,4,'',np,opts)).bytes)
    if(bayer) assert.match(Buffer.from(result.bytes).subarray(0,2880).toString(),/NAXIS3\s*=\s*3/)
  }
  const mono=await streamed(Array(33).fill(light),'mean,shift',np)
  assert.deepEqual(mono.bytes,(await run([light,light],4,'',np,'mean,shift')).bytes)
  // The registration plane is green. Give red and blue different
  // distributions and keep a well resolved set of green stars.
  const rgb=[light,other].map(file=>new Blob([
    fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:3,NAXIS1:96,NAXIS2:96,NAXIS3:3}),
    calibration(5).slice(2880),file.slice(2880),calibration(30).slice(2880)]))
  assert.equal((await run([rgb[0]],0,'',np)).meta[2],3)
  assert.deepEqual((await streamed(rgb,'mean,shift',3*np)).bytes,(await run(rgb,4,'',np,'mean,shift')).bytes)
  assert.deepEqual((await streamed([fz,fz],'mean,track:0.4:0.3')).bytes,
    (await run([fz,fz],4,'',24,'mean,track:0.4:0.3')).bytes)
  await assert.rejects(streamed(triple,'mean,off,Lé',np))
  await assert.rejects(streamed(triple,'mean,shift,LLZ',np))
  await assert.rejects(streamed(triple,'mean,shift,LLF,bad',np))
  for(const settings of ['weighted,off','weighted,shift']) {
    assert.deepEqual((await streamed(rgb,settings,3*np)).bytes,(await run(rgb,4,'',np,settings)).bytes)
  }
  for(const turn of [3,4]){
    const late=swap(light,turn,altered(digits,6000))
    await assert.rejects(streamed([late,other,third],'weighted,off',np,triple),changed)
  }
  const empty=[calibration(2),calibration(2)]
  await assert.rejects(streamed(empty,'mean,shift',np),/star signal/)
  assert.ok(updates.some(v=>v.includes('Registering')))
  assert.ok(updates.some(v=>v.includes('Building masters')))

  await assert.rejects(streamed([fz,fz],'mean,off,LD'))
  await assert.rejects(streamed([fz,fz],'mean,off,LLD'))
  await assert.rejects(streamed([fz,fz],'mean,off,LLD,median:median:median:night'))
  await assert.rejects(streamed(Array(513).fill(fz)))
  const inputs = Array(420).fill(fz)
  assert.deepEqual((await streamed(inputs,'weighted,off')).bytes,(await run([fz,fz],4,'',24,'weighted,off')).bytes)
  assert.ok(updates.some(v=>v.includes('Measuring sky noise')))
  assert.deepEqual((await streamed(inputs)).bytes,(await run([fz,fz],4,'',24)).bytes)
  assert.ok(updates.length && read.length>420)
  const w=611,h=407,pixels=w*h
  function plane(k) {
    const bytes=Buffer.alloc(pixels*4)
    for(let i=0;i<pixels;i++) bytes.writeFloatBE(k+i%17,4*i)
    return new Blob([fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:w,NAXIS2:h}),bytes])
  }
  const five=[100,130,3,12,30].map(plane)
  const weightedPlan='weighted,off,LLBDF'
  assert.deepEqual((await streamed(five,weightedPlan,pixels)).bytes,(await run(five,4,'',pixels,weightedPlan)).bytes)
  const plan='mean,off,LLBDF'
  const corrected=await streamed(five,plan,pixels)
  assert.deepEqual(corrected.bytes,(await run(five,4,'',pixels,plan)).bytes)
  await assert.rejects(streamed([...five.slice(0,4),plane(-3)],plan,pixels))
  const flatBytes=Buffer.from(await five[4].arrayBuffer())
  // The full scan uses two ranges. Check the first header, both
  // normalisation reads and subsequent reuse during reduction.
  for(const turn of [2,3,4,5,6,7]){
    const at=turn===3?40:turn===2||turn===5||turn===7?flatBytes.length-1:2880
    const fake=swap(five[4],turn,altered(flatBytes,at))
    await assert.rejects(streamed([...five.slice(0,4),fake],plan,pixels,five),changed)
  }
  // Cross the old file, input and pixel limits with a short final tile.
  const large=await streamed(Array(175).fill(five[0]),'mean,off',pixels)
  assert.deepEqual(large.bytes,(await run([five[0],five[0]],4,'',pixels)).bytes)
  assert.ok(Math.max(...read)<five[0].size)
  const splitReads=read.length
  // Multiple requests across the first image then another split image.
  // Change the tail during registration, then compare an intact retry
  // with the ordinary path through a short final tile.
  const wide=1040, many=wide*wide
  const head=fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:wide,NAXIS2:wide})
  const bytes=Buffer.alloc(many*4)
  for(let i=0;i<many;i++)bytes.writeFloatBE((i*73%203)/127,i*4)
  const full=new Blob([head,bytes])
  const part=await full.arrayBuffer()
  const fresh=[full,full]
  const badTail=swap(full,Math.ceil(full.size/524288)+3,altered(part,part.byteLength-1))
  await assert.rejects(streamed([badTail,full],'mean,track:1:0',many,fresh),changed)
  assert.deepEqual((await streamed(fresh,'mean,track:1:0',many)).bytes,
    (await run(fresh,4,'',many,'mean,track:1:0')).bytes)
  const middle=await full.slice(0,full.size).arrayBuffer()
  const interrupted=swap(full,Math.ceil(full.size/524288)+5,altered(middle,131072*4+65536))
  await assert.rejects(streamed([full,interrupted],'mean,track:1:0',many,fresh),changed)
  assert.deepEqual((await streamed(fresh,'mean,track:1:0',many)).bytes,
    (await run(fresh,4,'',many,'mean,track:1:0')).bytes)
  assert.ok(Math.max(...read.slice(splitReads))<full.size)
  // A larger than usual header in the middle must not shift later
  // entries or discard a calibration group already examined.
  const medium=Buffer.from(await five[1].arrayBuffer())
  const end=medium.indexOf('END'.padEnd(80))
  assert.ok(end>=0)
  const longer=new Blob([medium.subarray(0,end),Buffer.alloc(10*2880,32),medium.subarray(end)])
  const longSet=[five[0],longer,...five.slice(2)]
  assert.deepEqual((await streamed(longSet,plan,pixels)).bytes,corrected.bytes)
  await assert.rejects(streamed([longer.slice(0,20000),five[0]]))
  // The verifier can finish at an exact 512 KiB boundary or split
  // a file across requests. The final partial block includes padding.
  const pad=(blob,n)=>new Blob([blob,Buffer.alloc(n-blob.size)])
  const exact=pad(five[1],1048576)
  const overflow=pad(five[2],20*1024*1024+8193)
  const seams=[five[0],exact,overflow,...five.slice(3)]
  assert.deepEqual((await streamed(seams,plan,pixels)).bytes,corrected.bytes)
  const changedPadding=new Blob([overflow.slice(0,-1),new Uint8Array([33])])
  await assert.rejects(streamed([five[0],exact,changedPadding,...five.slice(3)],plan,pixels,seams),changed)
  const tiny=new Blob([fzHeader({SIMPLE:'T',BITPIX:8,NAXIS:2,NAXIS1:1,NAXIS2:1}),new Uint8Array([7])])
  assert.deepEqual((await streamed(Array(512).fill(tiny))).bytes,(await run([tiny,tiny],4,'',1)).bytes)
  const broken={size:five[0].size,slice:(start,end)=>five[0].slice(start,end-1)}
  await assert.rejects(streamed([broken,five[1]],'mean,off',pixels,five.slice(0,2)),/Incomplete file/)
  const left=await streamed(five,plan,pixels)
  assert.deepEqual(left.bytes,corrected.bytes)
  const malformed={files:[fz,fz],symbol:'bm_ranges',argument:'mean,off',a:4,b:93,header:8192,capacity:8000}
  await assert.rejects(execute(wasm,{...malformed,ranges:16777216}),changed)
  malformed.argument+='\nverify='+expectedKey.repeat(2)
  for(const ranges of [1,800,16777217,2**32,-1])
    await assert.rejects(execute(wasm,{...malformed,ranges}),RangeError)
  await assert.rejects(execute(wasm,{...malformed,ranges:16777216,capacity:2**32-1}),RangeError)
  await assert.rejects(execute(wasm,{...malformed,ranges:16777216,files:[fz,undefined]}),RangeError)
  console.log('Range reads matched in-memory FITS, calibration and short tails')
}
await assert.rejects(run([fz.slice(0,5762)],0))
await assert.rejects(run([new Blob([fzPrimary,fzHeader({...fzMeta,ZVAL2:4}),fzTable])],0))
const defaultRows = {...fzMeta,ZNAME1:"'BYTEPIX'",ZVAL1:2}
for (const key of ['ZTILE1','ZTILE2','ZNAME2','ZVAL2']) delete defaultRows[key]
const implicit = new Blob([fzPrimary,fzHeader(defaultRows),fzTable])
assert.deepEqual((await run([implicit],4,'',24)).bytes,unpacked.bytes)
for (const invalid of [{...defaultRows,ZTILE2:1},{...fzMeta,ZVAL1:24},
  {...fzMeta,ZNAME1:"'BYTEPIX'",ZVAL1:2},{...defaultRows,ZVAL1:4}]) {
  await assert.rejects(run([new Blob([fzPrimary,fzHeader(invalid),fzTable])],0))
}
const fzCorrupt = Buffer.from(fzTable)
fzCorrupt.writeUInt32BE(0xffffffff,12)
await assert.rejects(run([new Blob([fzPrimary,fzHeader(fzMeta),fzCorrupt])],0))
const raw = Buffer.alloc(166)
raw.write('II')
raw.writeUInt16LE(42,2)
raw.writeUInt32LE(8,4)
raw.writeUInt16LE(12,8)
const dngTags = [[256,4,1,2],[257,4,1,2],[258,3,1,16],[259,3,1,1],[262,3,1,32803],
  [273,4,1,158],[277,3,1,1],[278,4,1,2],[279,4,1,8],[33421,3,2,0x20002],[33422,1,4,0x10102],[50706,1,4,0x401]]
dngTags.forEach(([tag,type,count,value],i)=>{
  const p=10+12*i
  raw.writeUInt16LE(tag,p);raw.writeUInt16LE(type,p+2);raw.writeUInt32LE(count,p+4);raw.writeUInt32LE(value,p+8)
})
;[60000,100,100,65535].forEach((x,i)=>raw.writeUInt16LE(x,158+2*i))
const mosaic=new Blob([raw])
const rgbDng=await run([mosaic],4,'debayer=auto',4)
assert.equal(new DataView(rgbDng.bytes).getFloat32(2880),65535)
assert.deepEqual((await run([mosaic,mosaic],4,'',4)).bytes,rgbDng.bytes)
const fitsMosaic = Buffer.from((await run([mosaic],4,'',4)).bytes)
assert.match(fitsMosaic.toString('ascii',0,2880),/BAYERPAT.*BGGR/)
const rawFits = new Blob([fitsMosaic])
await assert.rejects(run([a],1,'debayer=auto',6),/Bayer pattern/)
const rawMaster = await run([rawFits,rawFits],4,'',4)
assert.match(Buffer.from(rawMaster.bytes).toString('ascii',0,2880),/BAYERPAT.*BGGR/)
// Only the new explicit stored row direction differs from a plain DNG.
// Verify the entire header, padding and data against the expected FITS.
const explicitRows = Buffer.from(new Uint8Array(rgbDng.bytes))
const rowAt = explicitRows.indexOf('END')
assert.equal(rowAt,6*80)
explicitRows.write("ROWORDER= 'TOP-DOWN'".padEnd(80)+'END',rowAt)
const reopened = await run([new Blob([rawMaster.bytes])],4,'debayer=auto',4)
assert.deepEqual(Buffer.from(reopened.bytes),explicitRows)
const turnedMosaic = await run([rawFits],4,'rotate=90',4)
assert.match(Buffer.from(turnedMosaic.bytes).toString('ascii',0,2880),/BAYERPAT.*GBRG/)
const turnedMosaicRgb = await run([new Blob([turnedMosaic.bytes])],4,'debayer=auto',4)
const turnedRows = Buffer.from(explicitRows)
turnedRows.write("BMGRID  = '2,2,0,1,-2,1'".padEnd(80)+'END',rowAt+80)
assert.deepEqual(Buffer.from(turnedMosaicRgb.bytes),turnedRows)

// Apply darks to the same detector coordinates even after a nested turn.
{
  const header = fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:8,NAXIS2:6,
    BAYERPAT:"'RGGB'",XORGSUBF:12,YORGSUBF:8,CCDSEC:"'[1:8,1:6]'"})
  const data = Buffer.alloc(2880)
  for(let i=0;i<48;i++) data.writeFloatBE(i+1,4*i)
  const src = new Blob([header,data])
  const edit = async(f,op)=>new Blob([(await run([f],4,op,48)).bytes])
  const a = await edit(src,'crop=2,0,4,4')
  const b = await edit(src,'crop=4,0,4,4')
  const c = await edit(await edit(src,'crop=1,0,6,6'),'crop=1,0,4,4')
  const runDark = d=>run([a,a,d],4,'',48,'mean,off,LLD')
  const check = await runDark(c)
  for(let i=0;i<16;i++) assert.equal(new DataView(check.bytes).getFloat32(2880+4*i),0)
  await assert.rejects(runDark(b),/detector windows/)
  await assert.rejects(runDark(await edit(a,'mirror')),/detector windows|Bayer/)
  const turns = await edit(await edit(a,'rotate=90'),'rotate=270')
  assert.deepEqual((await runDark(turns)).bytes,check.bytes)
  const master = async(x,y,mode)=>new Blob([(await run([x,y],4,'',48,mode+',off')).bytes])
  for(const mode of ['mean','median']) {
    const saved = await master(c,turns,mode)
    assert.deepEqual((await runDark(saved)).bytes,check.bytes)
    await assert.rejects(runDark(await master(b,b,mode)),/detector windows/)
    const mixed = await master(a,b,mode)
    assert.match(Buffer.from(await mixed.arrayBuffer()).toString('ascii',0,2880),/BMGRID.*MIXED/)
    await assert.rejects(runDark(mixed),/detector windows/)
  }
}
const namedMosaic = Buffer.from(fitsMosaic)
namedMosaic.write("OBJECT  = 'Whirlpool'".padEnd(80)+'END',namedMosaic.indexOf('END'))
const namedRgb = await run([new Blob([namedMosaic])],4,'debayer=auto',4)
const namedHeader = Buffer.from(namedRgb.bytes).toString('ascii',0,2880)
assert.match(namedHeader,/OBJECT  = 'Whirlpool'/)
assert.doesNotMatch(namedHeader,/BAYERPAT|XBAYROFF|YBAYROFF/)
const phase = Buffer.from(fitsMosaic)
phase.write('RGGB',phase.indexOf('BGGR'))
await assert.rejects(run([rawFits,new Blob([phase])],4,'',4),/dimensions|Bayer/)
const rgbFits = new Blob([rgbDng.bytes])
const drift = 'mean,track:0.5:0'
assert.deepEqual((await run([rawFits,rawFits],4,'',4,drift)).bytes,(await run([rgbFits,rgbFits],4,'',4,drift)).bytes)
const rejected = await run([rawFits,rawFits,rawFits],4,'',4,'rejection,off')
assert.doesNotMatch(Buffer.from(rejected.bytes).toString('ascii',0,2880),/BAYERPAT/)
raw[54]=7
await assert.rejects(run([new Blob([raw])],0))
// One lossless two-component scan with +1 and -1 followed by two zero deltas.
const sof3=Buffer.from('ffd8ffc3000e0c0002000102001100011100ffc4001500010100000000000000000000000000000001ffda000a0200000100010000b0ffd9','hex')
const lossless=Buffer.concat([raw.subarray(0,158),sof3])
lossless.writeUInt16LE(12,42)
lossless.writeUInt32LE(sof3.length,114)
const decodedRaw=new DataView((await run([new Blob([lossless])],4,'',4)).bytes)
assert.deepEqual([0,1,2,3].map(i=>decodedRaw.getFloat32(2880+4*i)),[2049,2047,2049,2047])
lossless[lossless.length-1]=0
await assert.rejects(run([new Blob([lossless])],0))
// Two vertical slices, two lossless JPEG predictors, no RGB preview.
const camera = Buffer.alloc(106)
camera.write('II')
camera.writeUInt16LE(42,2)
camera.writeUInt32LE(16,4)
camera.write('CR',8)
camera[10]=2
camera.writeUInt32LE(22,12)
camera.writeUInt16LE(6,22)
const scan = Buffer.concat([sof3.subarray(0,-3),Buffer.from([178,165,95,255,217])])
scan.writeUInt16BE(2,9)
const tags=[[259,3,1,6],[273,4,1,106],[279,4,1,scan.length],[0xc5e0,4,1,3],[0xc640,3,3,100],[0xc6c5,4,1,1]]
tags.forEach(([tag,type,n,value],i)=>{
  const at=24+12*i
  camera.writeUInt16LE(tag,at)
  camera.writeUInt16LE(type,at+2)
  camera.writeUInt32LE(n,at+4)
  camera.writeUInt32LE(value,at+8)
})
camera.writeUInt16LE(1,100)
camera.writeUInt16LE(2,102)
camera.writeUInt16LE(2,104)
const cr2=new Blob([camera,scan])
const counts=new DataView((await run([cr2],4,'',8)).bytes)
assert.deepEqual(Array.from({length:8},(_,i)=>counts.getFloat32(2880+4*i)),[2049,2047,2048,2048,2050,2047,2048,2049])
assert.deepEqual((await run([cr2],4,'debayer=auto',8)).bytes,(await run([cr2,cr2],4,'',8)).bytes)
camera[92]=4
await assert.rejects(run([new Blob([camera,scan])],0))
const original = await run([a], 1)
assert.equal(original.bytes.byteLength, 24)
const rot = await run([a], 1, 'rotate=270')
assert.deepEqual(rot.meta.slice(0, 2), [2,3])
assert.equal(new Uint8Array(rot.bytes)[0],16)
const master = await run([a,ppm(30)], 4)
assert.equal(new Uint8Array((await run([new Blob([master.bytes])], 1)).bytes)[0],20)
for (const mode of [2,3,4,5]) {
  const result = await run([a], mode, 'mirror\ndevelop=0,1,1,0,1,0,0,0.5,0,1,0,0.25,0.5,0.75')
  const decoded = await run([new Blob([result.bytes])], 1)
  assert.deepEqual(decoded.meta.slice(0,2), [3,2])
  if (mode !== 3) assert.equal(new Uint8Array(decoded.bytes)[0],32)
}
await assert.rejects(run([a],1,'dark=/private/image'))
await assert.rejects(run([new Blob(['corrupt'])],0))
await assert.rejects(run(Array(33).fill(a), 4))
await assert.rejects(run([a,sample],4), /dimensions/)
const field = new Uint8Array(17*17*3).fill(2)
field.fill(77, (8*17+8)*3, (8*17+9)*3)
field.fill(27, (8*17+9)*3, (8*17+10)*3)
const star = new Blob(['P6\n17 17\n255\n',field])
const defects = field.slice()
defects[3*(3*17+3)] = 255
const sensor = new Blob(['P6\n17 17\n255\n',defects])
const repaired = await run([sensor],4,'cosmetic=6\nlens=0,0',289)
assert.deepEqual(repaired.bytes,(await run([star],4,'',289)).bytes)
assert.deepEqual((await run([sensor],4,'badpixels=3,3',289)).bytes,repaired.bytes)
await assert.rejects(run([sensor],4,'badpixels=17,4',289))
await assert.rejects(run([sensor],4,'cosmetic=6,cfa',289))
await assert.rejects(run([sensor],4,'lens=-2,1.5',289))
await run([star],4,'lens=-0.1,0.02',289)
const grid = new Uint8Array(96*96*3)
const catalogPairs = [1720,2234,3961,6838,7501,8128,6071].map((pos,i) => {
  grid.fill(240-i,3*pos,3*pos+3)
  return [10+Math.floor(pos/96)/1000,(pos%96)/1000]
})
const guide = new Blob(['P6\n96 96\n255\n',grid])
const seeing = new Uint8Array(96*96*3)
for(const pos of [1940,1980,5780,5820]){
  for(let y=-6;y<=6;y++)for(let x=-6;x<=6;x++){
    let i=3*(pos+y*96+x)
    seeing.fill(Math.round(180*Math.exp(-(x*x+y*y)/(2*1.3**2))),i,i+3)
  }
}
const starsImage = new Blob(['P6\n96 96\n255\n',seeing])
const sharpened = await run([starsImage],4,'deconv=2,auto',96*96)
assert.ok(new DataView(sharpened.bytes).getFloat32(2880+4*1940)>180/255)
await assert.rejects(run([guide],4,'deconv=2,auto',96*96))
const guided = await run([guide],4,'identify='+catalogPairs.flat().join(','),96*96)
assert.match(Buffer.from(guided.bytes,0,2880).toString(),/BMSTARS\s*=\s+7 /)
await assert.rejects(run([guide],4,'identify=12,23,15,28',96*96))
const tryIndex = files=>execute(wasm,{files,symbol:'bm_run',
  argument:'mean,off\n',a:10,b:0,header:8192,capacity:0})
await assert.rejects(tryIndex([guide,new Blob(['BMSKY002'])]),/sky index/)
await assert.rejects(tryIndex([guide]),/sky index/)
await assert.rejects(tryIndex([guide,guide,guide]),/sky index/)
const balance = 'solve=20,20,10,10,60,20,10.1,10,20,60,10,10.1\nfieldcolor=3,10,10,2,0.5,10.1,10,2,0.5,10,10.1,2,0.5'
const correctedColor = new DataView((await run([starsImage],4,balance,96*96)).bytes)
for (const [channel,gain] of [2,1,0.5].entries()) assert.ok(Math.abs(correctedColor.getFloat32(2880+4*(1940+9216*channel))-gain*180/255)<1e-6)
await assert.rejects(run([starsImage],4,balance.replace('10.1,10,2','10.1,10,8'),96*96))
const measured = await run([star],6,'',289,'8,8,2')
const layers = await Promise.all(['stars=1','starless=1','stargain=1'].map(op=>run([star],4,op,289)))
const planes = layers.map(layer=>new DataView(layer.bytes))
for(let i=2880;i<2880+289*12;i+=4) assert.ok(Math.abs(planes[0].getFloat32(i)+planes[1].getFloat32(i)-planes[2].getFloat32(i))<1e-6)
await run([star],1,'denoise=0.3\ndeconv=2,2.1',289)
await assert.rejects(run([star],1,'deconv=3,50',289))
// Opposite layer values can erase faint signed input when added in float32.
{
  const header = fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:3,NAXIS1:17,NAXIS2:17,NAXIS3:3})
  const data = Buffer.alloc(5760)
  for (let c=0;c<3;c++) {
    for (let j=0;j<289;j++) data.writeFloatBE([4,-1,-2][c],4*(289*c+j))
    data.writeFloatBE([-1e-9,1e-9,-1e-8][c],4*(289*c+144))
  }
  const input = new Blob([header,data])
  for (const amount of [1,.5,.05,0]) {
    const [stars,rest] = await Promise.all(['stars','starless'].map(async name=>
      new DataView((await run([input],4,name+'='+amount,289)).bytes)))
    const round = Buffer.alloc(4)
    for (let j=0;j<289*12;j+=4) {
      const component = stars.getFloat32(2880+j)
      round.writeFloatBE(component+rest.getFloat32(2880+j))
      assert.ok(Math.abs(round.readUInt32BE()-data.readUInt32BE(j))<=2)
      if (amount && j===4*(289+144)) assert.ok(component>0 && component<1e-7)
    }
  }
  await assert.rejects(run([input],4,'deconv=3,2.5',289),/negative/i)
}
// Signed noise reduction conserves the sum and keeps flat planes exact.
{
  const header=fzHeader({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:41,NAXIS2:43})
  const data=Buffer.alloc(8640)
  for(let i=0;i<41*43;i++) {
    const x=i%41-20,y=Math.floor(i/41)-21
    data.writeFloatBE(((i*43+Math.floor(i/17))%101)/101-.5+80*Math.exp(-(x*x+y*y)/4),4*i)
  }
  const input=new Blob([header,data])
  const clean=new DataView((await run([input],4,'denoise=0.5',41*43)).bytes)
  let error=0,changed=0
  for(let i=0;i<41*43;i++){
    const delta=clean.getFloat32(2880+4*i)-data.readFloatBE(4*i)
    error+=delta
    if(delta) changed++
  }
  assert.ok(changed>0 && Math.abs(error)<1e-4)
}
const ties = 'solve=8,8,359.99,0,14,8,0.01,0,8,14,359.99,0.02'
const plate = await run([star],4,ties+'\nstarcolor=8,8,2,1.1,0.9',289)
const position = await run([new Blob([plate.bytes])],6,'',289,'8,8,2')
const csv = 'id,ra,dec,known_mag\nA,359.99,0,10\n'
const catalog = await execute(wasm,{files:[new Blob([plate.bytes])],symbol:'bm_run',
  argument:'2\n'+JSON.stringify(csv)+'\n',a:7,b:0,header:8192,capacity:65536})
assert.equal(JSON.parse(catalog.message)[0][0],'A')
assert.equal(Number(Buffer.from(catalog.bytes).toString().split('\n')[1].split(',')[7]),10)
assert.ok(Math.abs(position.meta[6]-359.990833333)<1e-7 && Math.abs(position.meta[7])<1e-7)
await assert.rejects(run([star],4,'solve=0,0,1,1,1,1,2,2,2,2,3,3',289))
const inspection = await run([star],0,'',289,'inspect')
assert.equal(inspection.meta[10],1)
assert.equal(inspection.meta[16],0)
assert.ok(inspection.meta[15]>0)
assert.ok(inspection.meta[12]>0)
const extreme = field.slice()
for (let i=0;i<extreme.length;i+=3) {
  extreme[i] = i%2===0 ? 255 : 0
  extreme[i+2] = 255
}
const colorQuality = await run([new Blob(['P6\n17 17\n255\n',extreme])],0,'',289,'inspect')
assert.deepEqual(colorQuality.meta.slice(10,14),inspection.meta.slice(10,14))
const monoStar = new Blob([(await run([star],4,'mono',289)).bytes])
const monoQuality = await run([monoStar],0,'',289,'inspect')
const monoPreview = await run([monoStar],1,'auto',289)
assert.deepEqual(monoQuality.meta.slice(10,14),inspection.meta.slice(10,14))
assert.deepEqual([0,8*17+8,8*17+9].map(n=>new Uint8Array(monoPreview.bytes)[4*n]),[0,255,200])
assert.deepEqual((await run([monoStar],4,'',289)).bytes,await monoStar.arrayBuffer())
const pair = (a,b)=>new Blob(['P6\n2 1\n255\n',new Uint8Array([a,a,a,b,b,b])])
const lights = [pair(12,22),pair(14,24)]
const drizzle = await run(lights,4,'',8,'drizzle,off')
assert.deepEqual((await run([new Blob([drizzle.bytes])],0)).meta.slice(0,2),[4,2])
await assert.rejects(run(lights,4,'',8,'drizzle,similarity'))
const map = await run([lights[0],lights[0],lights[1]],4,'',2,'rejection,off')
assert.equal(new DataView(map.bytes).getFloat32(2880),1)
const weighted = await run(lights,4,'',2,'weighted,off')
assert.ok(Math.abs(new DataView(weighted.bytes).getFloat32(2880)-12/255)<1e-6)
await assert.rejects(run([...lights,pair(2,2)],4,'',2,'mean,off,LLD,median:mean:mean:date'))
const calibrated = await run([...lights,pair(2,2),pair(1,3)],4,'',2,'mean,off,LLDF')
const clippedMaster = await run([...lights,pair(2,2),pair(2,2),pair(100,100),pair(1,3)],4,'',2,'mean,off,LLDDDF,mean:mad:median')
assert.deepEqual(clippedMaster.bytes,calibrated.bytes)
const fitCal = await Promise.all([...lights,pair(2,2),pair(2,2),pair(100,100),pair(1,3)].map(async file=>new Blob([(await run([file],4)).bytes])))
assert.deepEqual((await run(fitCal,4,'',2,'mean,off,LLDDDF,mean:mad:median')).bytes,calibrated.bytes)
await assert.rejects(run(fitCal,4,'',2,'mean,off,LLDDDF,mean:mad:median:date'))
await assert.rejects(run(fitCal,4,'',2,'mean,off,LLD'))
await assert.rejects(run([...lights,pair(2,2)],4,'',2,'mean,off,LLD,median:mad:median'))
// Exercise multiple 256-sample blocks and a partial block in each channel.
// Compare both in-memory PPM and tiled FITS with an independent numeric sort.
{
  const width = 257
  const frames = Array.from({length:32},(_,k)=>new Blob(['P6\n257 1\n255\n',
    Uint8Array.from({length:width*3},(_,i)=>k<2 ? 80 : ((k*13+i*29)%23)*10)]))
  const samples = await Promise.all(frames.map(async f=>(await run([f],4,'',width)).bytes))
  const source = samples.map(b=>new DataView(b))
  const converted = samples.map(b=>new Blob([b]))
  for(const n of [3,4,15,16,29,30]) {
    const options = 'mean,off,LL'+'B'.repeat(n)
    const memory = await run(frames.slice(0,n+2),4,'',width,options)
    const tiled = await run(converted.slice(0,n+2),4,'',width,options)
    const expected = new DataView(memory.bytes)
    const disk = new DataView(tiled.bytes)
    for (let i=0;i<width*3;i++) {
      const offset=2880+i*4
      const values=source.slice(2,n+2).map(b=>b.getFloat32(offset)).sort((a,b)=>a-b)
      const mid=Math.fround((values[(n-1)>>1]+values[n>>1])/2)
      const corrected=Math.fround(source[0].getFloat32(offset)-mid)
      assert.equal(expected.getFloat32(offset),corrected)
      assert.equal(disk.getFloat32(offset),corrected)
    }
  }
}
const driftCal = 'mean,track:0.5:0,LLDDDF,mean:mad:median'
const alignedCal = await run([...lights,pair(2,2),pair(2,2),pair(100,100),pair(1,3)],4,'',2,driftCal)
assert.deepEqual((await run(fitCal,4,'',2,driftCal)).bytes,alignedCal.bytes)
const calibratedPixels = new DataView(calibrated.bytes)
for(let i=0;i<6;i++) assert.ok(Math.abs(calibratedPixels.getFloat32(2880+4*i)-(i%2?14:22)/255)<1e-7)
await assert.rejects(run([...lights,pair(0,0)],4,'',2,'mean,off,LLF'),/flat/)
assert.ok(Math.abs(measured.meta[0]-8.25)<1e-5)
assert.equal(measured.meta.length,9)
assert.equal(position.meta.length,11)
const fits = await run([a],4)
const truncated = new Blob([fits.bytes.slice(0,2881)])
await assert.rejects(run([truncated],0),/incomplete/)
console.log('Web engine smoke tests passed')

// Drive the compiled UI through the same command/event ABI as the browser.
const ui = await WebAssembly.compile(await readFile(modules+'editor.wasm'))
assert.deepEqual(WebAssembly.Module.imports(ui), [])
const {exports:w} = await WebAssembly.instantiate(ui)
let handle = w.ui_open()
const cap = 1024*1024
const out = w.blood_alloc(cap,16)
function event(...parts) {
  const input = Buffer.from(JSON.stringify(parts))
  const addr = w.blood_alloc(input.length,16)
  new Uint8Array(w.memory.buffer,addr,input.length).set(input)
  const n = w.ui_event(handle,addr,input.length,out,cap)
  w.blood_free(addr,input.length)
  assert.ok(n > 0 && n <= 8*1024*1024)
  if (n<=cap) return JSON.parse(Buffer.from(w.memory.buffer,out,n).toString())
  const large=w.blood_alloc(n,16)
  try {
    assert.equal(w.ui_event(handle,out,0,large,n),n)
    assert.equal(w.ui_event(handle,out,0,out,cap),0)
    return JSON.parse(Buffer.from(w.memory.buffer,large,n).toString())
  } finally { w.blood_free(large,n) }
}
const job = ops=>ops.find(c=>c[0]==='run')
async function complete(ops,preview=a) {
  const [,id,,symbol,keys,argument,mode,quality,header,capacity] = job(ops)
  const {message,bytes} = await execute(wasm,{files:keys.split(',').map(key=>key==='10'?star:key==='96'?fz:preview),symbol,argument,
    a:+mode,b:+quality,header:+header,capacity:+capacity})
  return {bytes,ops:event('done',id,'',message)}
}
assert.ok(event('init').some(c=>c[1]==='sliders'))
const opening = await complete(event('files','pick','1','test.ppm','29','1'))
const preview = await complete(opening.ops)
assert.equal(preview.bytes.byteLength,24)
event('resize','main','393','600')
event('resize','viewport','393','208')
// A point under the viewer center stays there as the device rotates.
// The fixture is a 3 × 2 image. After zooming in, halving the usable width
// and height should halve both translations.
const transformOf = ops=>ops.find(c=>c[0]==='style' && c[1]==='photo' && c[2]==='transform')?.[3]
event('click','plus')
event('click','plus')
event('pointerdown','viewport','17','120','80','0.5','0.5')
const movedView = event('pointermove','viewport','17','144','94','0.5','0.5')
assert.equal(transformOf(movedView),'translate(24.0px,14.0px)')
event('pointerup','viewport','17','144','94','0.5','0.5')
const smallView = event('resize','viewport','202.5','105')
assert.equal(transformOf(smallView),'translate(12.0px,7.0px)')
assert.equal(transformOf(event('resize','viewport','393','208')),'translate(24.0px,14.0px)')
event('click','fit')
event('click','actual')
const actualView = event('resize','viewport','202.5','105')
assert.equal(actualView.find(c=>c[1]==='photo' && c[2]==='width')[3],'3.0px')
event('click','fit')
// A 300 × 200 CSS pixel image in a 312 × 202 viewport. Keep the same
// detector position under the pinch midpoint, even when both fingers move.
event('resize','viewport','312','202')
const touch = (type,id,x,y,u,v)=>event('pointer'+type,'canvas',String(id),String(x),String(y),String(u),String(v))
touch('down',1,156,126,.5,.625)
touch('down',2,231,126,.75,.625)
assert.equal(transformOf(touch('move',2,306,126,1,.625)),'translate(0.0px,-25.0px)')
assert.equal(transformOf(touch('move',1,81,126,.375,.625)),'translate(-75.0px,-50.0px)')
touch('up',2,306,126,.75,.625)
assert.deepEqual(touch('up',1,81,126,.5,.625),[['guard','','off']])
event('click','fit')
touch('down',3,231,126,.75,.625)
assert.equal(transformOf(touch('up',3,231,126,.75,.625)),'translate(-75.0px,-25.0px)')
touch('down',4,231,126,.75,.625)
touch('move',4,175,126,.65,.625)
touch('move',4,231,126,.84375,.625)
// Returning to the starting point after a drag must never count as a tap.
assert.deepEqual(touch('up',4,231,126,.75,.625),[['guard','','off']])
touch('down',5,156,126,.5,.625)
touch('down',6,231,126,.75,.625)
event('resize','viewport','202.5','105')
assert.deepEqual(touch('move',6,306,126,1,.625),[['guard','','off']])
event('click','fit')
event('resize','viewport','393','208')
event('pointerdown','dividerHandle','9','195','300')
const drag = event('pointermove','dividerHandle','9','195','330')
assert.ok(drag.some(c=>c[0]==='style' && c[2]==='--split' && Number.parseFloat(c[3])===53))
const revert = event('pointercancel','dividerHandle','9','195','330')
assert.ok(revert.some(c=>c[0]==='style' && c[2]==='--split' && c[3]===''))
assert.ok(preview.ops.some(c=>c[0]==='paint' && c[1]==='canvas'))
event('change','autoEdits','true')
const edited = await complete(event('change','number-2','1','true'))
assert.equal(new Uint8Array(edited.bytes)[0],20)
const recovery = edited.ops.find(c=>c[0]==='store' && c[1]==='bloodmoonRecovery')[2]
assert.ok(event('storage','bloodmoonRecovery',recovery).some(c=>c[0]==='show'))
event('click','keep')
assert.ok(event('click','forgetEdits').some(c=>c[0]==='store' && c[2]===''))
await complete(event('click','angle-1'))
await complete(event('click','angle-1'))
const recipe = event('click','save').find(c=>c[0]==='download')[2]
assert.equal(recipe.match(/rotate=90/g).length,1)
assert.ok(event('click','blindButton').some(c=>c[0]==='click'&&c[1]==='blindFile'))
const skyOps=event('files','blindFile','812','local.bmsky','2048','0')
const skyJob=skyOps.find(c=>c[0]==='run'&&c[1]==='blind')
assert.ok(skyJob && skyJob[4].endsWith(',812') && skyJob[5].includes('rotate=90'))
assert.ok(!skyJob[5].includes('develop=') && skyJob[6]==='10')
assert.ok(skyOps.some(c=>c[0]==='release'&&c[1]==='812'))
assert.ok(event('click','cancel').some(c=>c[0]==='stop'))
assert.ok(!event('done','blind','','plate=1,stale').some(c=>c[0]==='run'))
assert.ok(!event('click','cancel').some(c=>c[0]==='stop'||c[1]==='status'))
assert.equal(event('click','save').find(c=>c[0]==='download')[2],recipe)
const hugeOps=event('files','blindFile','813','big.bmsky','25200021','0')
assert.ok(hugeOps.some(c=>c[0]==='release'&&c[1]==='813')&&!hugeOps.some(c=>c[0]==='run'))
event('files','blindFile','814','local.bmsky','2048','0')
assert.ok(!event('done','blind','Invalid sky index.','').some(c=>c[0]==='run'))
assert.equal(event('click','save').find(c=>c[0]==='download')[2],recipe)
assert.match(recipe,/develop=0.0,1.0,1.0,0.0,1.0,0.0,0,/)
const checkpoint = event('click','saveEdits').find(c=>c[0]==='download')[2]
await complete(event('click','undo'))
event('files','editsFile','501','sky.bmedits',String(checkpoint.length),'1')
assert.ok(event('read','501',checkpoint).some(c=>c[0]==='show' && c[1]==='confirm'))
await complete(event('click','replace'))
assert.equal(event('click','save').find(c=>c[0]==='download')[2],recipe)
event('files','editsFile','502','bad.bmedits',String(checkpoint.length),'1')
assert.ok(event('read','502',checkpoint.replace('rotate=90','#~ dark=private')).some(c=>c[1]==='status' && c[2].includes('Invalid history')))
const bad = job(event('click','add','','true','debayer','RGGB'))
assert.ok(bad[5].includes('debayer'))
event('done','preview','Incompatible input')
assert.equal(event('click','save').find(c=>c[0]==='download')[2],recipe)
assert.ok(!job(event('click','undo'))[5].includes('rotate='))
assert.ok(job(event('click','redo'))[5].includes('rotate=90'))
event('click','cancel')
event('click','export')
assert.ok(event('change','source','pipeline').some(c=>c[1]==='filename' && c[3]==='test-master'))
event('input','filename','master')
assert.ok(!event('change','source','screen').some(c=>c[1]==='filename'))
event('change','source','pipeline')
const linear = job(event('submit','exportForm','','true','master','4','pipeline','93'))
assert.doesNotMatch(linear[5],/develop=|auto/)
// Inject the worker error at the editor boundary. A retry should retain the
// form and source, without scheduling another run or a download on failure.
const denied=event('done','export','Memory limit reached.')
assert.ok(denied.some(c=>c[0]==='show' && c[1]==='output'))
assert.ok(denied.some(c=>c[0]==='text' && c[1]==='exportError' && c[2].includes('Memory limit')))
assert.ok(!denied.some(c=>['binary','download','run'].includes(c[0]) ||
  (['prop','html'].includes(c[0]) && ['filename','source','format'].includes(c[1]))))
assert.ok(denied.some(c=>c[0]==='focus' && c[1]==='source'))
assert.equal(job(event('submit','exportForm','','true','master','4','pipeline','93'))[5],linear[5])
event('click','cancel')
const input = Buffer.from(fits.bytes)
input.writeFloatBE(-2,2880)
input.writeFloatBE(4,2884)
const saved = await run([new Blob([input])],4,linear[5].split('\n').slice(1).join('\n'))
const masterValues = new DataView(saved.bytes)
const values = Array.from({length:18},(_,i)=>masterValues.getFloat32(2880+4*i))
assert.equal(Math.min(...values),-2)
assert.equal(Math.max(...values),4)
await complete(event('click','screen'))
await complete(event('click','before'))
const returning = event('click','before')
assert.match(job(returning)[5],/auto$/)
await complete(returning)
assert.ok(event('click','export').some(c=>c[1]==='source' && c[3]==='edited'))
event('change','source','screen')
assert.match(job(event('submit','exportForm','','true','x','2','screen','93'))[5],/auto$/)
event('click','cancel')
assert.ok(event('files','pick','7','next.fit','29','2').some(c=>c[1]==='confirm'))
assert.ok(event('click','keep').some(c=>c[0]==='release' && c[1]==='7'))
const rows = event('files','multi','2','<a>.ppm','29','1','3','b.ppm','29','2','4','c.ppm','29','3')
assert.match(rows.find(c=>c[1]==='rows')[2],/&lt;a&gt;/)
const checks = await complete(rows)
const second = await complete(checks.ops)
const checked = await complete(second.ops)
const filtered = event('click','applyLimit','','true','100')
assert.ok(filtered.some(c=>c[1]==='stackCount' && c[2].startsWith('0 of 3')))
assert.ok(event('click','undoLimit').some(c=>c[1]==='stackCount' && c[2].startsWith('3 of 3')))
// Save a different field of view and locked stretch before changing both.
event('resize','viewport','393','208')
event('click','plus')
event('click','plus')
event('pointerdown','viewport','21','120','80','0.5','0.5')
const movedReview = event('pointermove','viewport','21','144','94','0.5','0.5')
event('pointerup','viewport','21','144','94','0.5','0.5')
assert.equal(transformOf(movedReview),'translate(24.0px,14.0px)')
const lockedPreview=event('click','match')
const lockedRecipe=job(lockedPreview)[5]
assert.match(lockedRecipe,/develop=/)
const displayed = await complete(lockedPreview)
const session = event('click','saveList').find(c=>c[0]==='download')[2]
event('click','fit')
await complete(event('click','match'))
assert.equal(JSON.parse(session)[1].length,3)
event('files','manifest','80','test.bmoon','140','0')
assert.ok(event('read','80','[]').some(c=>c[1]==='status' && c[2].includes('mismatch')))
event('files','manifest','81','test.bmoon','140','0')
const restoredPreview = event('read','81',session)
assert.equal(job(restoredPreview)[5],lockedRecipe)
const displayedAgain = await complete(restoredPreview)
assert.deepEqual(displayedAgain.bytes,displayed.bytes)
assert.equal(transformOf(displayedAgain.ops),'translate(24.0px,14.0px)')
const badView = JSON.parse(session)
assert.equal(badView[0][0],'Blood Moon 3')
badView[3][7]='80,load=hidden.fit'
event('files','manifest','82','test.bmoon','140','0')
assert.ok(event('read','82',JSON.stringify(badView)).some(c=>c[1]==='status' && c[2].includes('mismatch')))
assert.equal(transformOf(event('resize','viewport','202.5','105')),'translate(12.0px,7.0px)')
assert.equal(transformOf(event('resize','viewport','393','208')),'translate(24.0px,14.0px)')
const savedAgain=event('click','saveList').find(c=>c[0]==='download')[2]
assert.equal(savedAgain,session)
event('click','actual')
const exactReview=event('click','saveList').find(c=>c[0]==='download')[2]
event('click','fit')
event('files','manifest','83','test.bmoon','140','0')
const restoredActual=await complete(event('read','83',exactReview))
assert.equal(restoredActual.ops.find(c=>c[1]==='photo' && c[2]==='width')[3],'3.0px')
const perFrame=event('change','reviewStretch','linear')
assert.equal(job(perFrame)[5].trim(),'inspect')
await complete(perFrame)
const linearReview=event('click','saveList').find(c=>c[0]==='download')[2]
assert.equal(JSON.parse(linearReview)[3][4],'linear')
assert.equal(JSON.parse(linearReview)[3].length,5)
await complete(event('change','reviewStretch','auto'))
event('files','manifest','84','test.bmoon','140','0')
const restoredLinear=event('read','84',linearReview)
assert.equal(job(restoredLinear)[5].trim(),'inspect')
await complete(restoredLinear)
await complete(event('change','reviewStretch','auto'))
await complete(event('click','match'))
event('click','fit')
await complete(event('click','match'))
assert.ok(checked.ops.some(c=>c[1]==='integrate' && c[3]==='false'))
// Simulate a later read of a same-sized replacement under the same file key.
const originalList=event('click','saveList').find(c=>c[0]==='download')[2]
// Independent BLAKE3 of the 29 input bytes, excluding the worker's length prefix.
assert.equal(JSON.parse(originalList)[4][0],'c02dc4333d55aa6a9bd98d17aa30b274b31b7f9a8fb7ef733df49c51ff982d09')
await complete(event('click','pickframe-3'),ppm(11))
event('files','manifest','85','changed.bmoon','140','0')
assert.ok(event('read','85',originalList).some(c=>c[1]==='status' && c[2].includes('mismatch')))
await complete(event('click','pickframe-3'))
event('files','manifest','86','restored.bmoon','140','0')
await complete(event('read','86',originalList))
const legacySession=JSON.parse(originalList).slice(0,4)
legacySession[0][0]='Blood Moon 2'
event('files','manifest','87','old.bmoon','140','0')
const legacyResult=await complete(event('read','87',JSON.stringify(legacySession)))
assert.ok(legacyResult.ops.some(c=>c[1]==='status' && c[2].startsWith('Older session')))
assert.equal(event('click','saveList').find(c=>c[0]==='download')[2],originalList)
const otherPin = event('click','pin-4')
assert.ok(otherPin.some(c=>c[1]==='frameState' && /Ref 3/.test(c[2])))
const excluding = event('change','include-4','false')
assert.ok(excluding.some(c=>c[1]==='reference' && c[2].includes('<a>.ppm')))
event('click','undoChoice')
event('change','include-3','false')
for (const [id,pane] of [['workspace-1','1'],['stackSummary','2'],['workspace-0','0']]) {
  const change = event('click',id)
  assert.ok(change.some(c=>c[0]==='bool' && c[1]==='workspacePane'+pane && c[2]==='hidden' && c[3]==='false'))
}
const stack = event('click','integrate','','true','mean','off')
assert.ok(stack.some(c=>c[0]==='show' && c[1]==='confirm'))
event('click','keep')
event('click','develop')
assert.equal(event('click','save').find(c=>c[0]==='download')[2],recipe)
await complete(event('click','stack'))
event('click','integrate','','true','mean','off')
const accepted = event('click','replace')
assert.equal(job(accepted)[4],'4,2')
await assert.rejects(complete(accepted),/star signal/)
event('done','stack','No reliable star signal')
event('change','align','off')
event('click','integrate')
const retry = event('click','replace')
assert.equal(job(retry)[4],'2,4')
const result = await complete(retry)
assert.ok(result.ops.some(c=>c[0]==='retain' && c[2]==='stack-2.fits'))
event('click','cancel')
await complete(event('click','pickframe-3'))
const removed = event('click','discard-2')
assert.equal(job(removed)[4],'3')
await complete(removed)
const extra = event('files','multi','5','different.ppm','40','1')
assert.equal(job(extra)[4],'5')
const mismatch = event('done','review','','[4,2,1,0,0,0,1,0,1,0]')
assert.ok(mismatch.some(c=>c[1]==='stackError' && c[2].includes('different.ppm')))
assert.ok(!job(event('click','integrate')))
const noRef = event('change','align','off')
assert.ok(noRef.some(c=>c[1]==='pin-4' && c[3]==='true'))
// Registration follows the reference geometry, even when the list order stays fixed.
const stars = (delta,bg) => {
  const pixels=Buffer.alloc(400)
  pixels[0]=bg
  for(const index of [45,155,322]) pixels[index+delta]=delta ? 60 : 80
  return new Blob(['P6\n20 20\n255\n',Buffer.from([...pixels].flatMap(x=>[x,x,x]))])
}
const refA=stars(0,40), refB=stars(-19,0)
const turned = await run([refA],4,'rotate',400)
const rotated = await run([refA,new Blob([turned.bytes])],4,'',1600,'drizzle,similarity')
const repeated = await run([refA,refA],4,'',1600,'drizzle,off')
const pixelData = bytes => new DataView(bytes,2880)
const left = pixelData(rotated.bytes), right = pixelData(repeated.bytes)
for(let i=0;i<4800;i++) assert.ok(Math.abs(left.getFloat32(i*4)-right.getFloat32(i*4)) < 1e-6)
const report = await execute(wasm,{files:[refA,refB],symbol:'bm_run',argument:'shift\n',a:8,b:0,header:8192,capacity:8192})
assert.match(Buffer.from(report.bytes).toString(),/2,matched,3,0\.000000,/)
const vectors = await execute(wasm,{files:[refA,refB],symbol:'bm_run',argument:'shift\n',a:9,b:0,header:8192,capacity:0})
assert.deepEqual(JSON.parse(vectors.message).map(p=>p.slice(2)),[[0,0],[0,0],[0,0]])
const fpair=await Promise.all([refA,refB].map(async f=>new Blob([(await run([f],4,'',400)).bytes])))
for (const opts of ['median,shift','sigma,subpixel','sum,track:0.25:-0.8','rejection,correlation']) {
  assert.deepEqual((await run(fpair,4,'',400,opts)).bytes,(await run([refA,refB],4,'',400,opts)).bytes,opts)
}
const fieldMatch = await execute(wasm,{files:[refA,refA],symbol:'bm_run',argument:'correlation\n',a:8,b:0,header:8192,capacity:8192})
assert.match(Buffer.from(fieldMatch.bytes).toString(),/2,correlated,3,0\.000000,.*1\.000000/)
const moving = await run([refA,refB],4,'',400,'mean,track:1:-1')
assert.equal(new Uint8Array((await run([new Blob([moving.bytes])],1,'',400)).bytes)[45*4],70)
await assert.rejects(run([refA,refB],4,'',400,'mean,track:20:0'))
for(const [list,index] of [[[refA,refB],45],[[refB,refA],26]]) {
  const aligned = await run(list,4,'',400,'mean,shift')
  const drawn = await run([new Blob([aligned.bytes])],1,'',400)
  assert.equal(new Uint8Array(drawn.bytes)[index*4],70)
}
// Measurements use the processed frame before Light or display adjustments.
handle = w.ui_open()
event('init')
const small = await complete(event('files','pick','10','star.ppm',String(star.size),'1'))
await complete(small.ops)
event('click','tab-measure')
const centered = event('click','aim-go','','true','8','8','2')
const detail = ops=>ops.find(c=>c[0]==='drawImage' && c[1]==='loupe').slice(3).map(Number)
assert.deepEqual(detail(centered),[-2,-2,13,13])
const sampleAtCenter = ops=>{
  const [dx,dy,w,h] = detail(ops)
  return field[3*((Math.floor(h/2)-dy)*17+Math.floor(w/2)-dx)]
}
assert.equal(sampleAtCenter(centered),77)
const center = await complete(centered)
assert.match(center.ops.find(c=>c[0]==='html' && c[1]==='readings')[2],/8\.2500/)
const moved = event('click','aim-right','','true','8','8','2')
assert.equal(sampleAtCenter(moved),27)
assert.match(job(moved)[5],/^9,8,2/)
await complete(moved)
const edge = event('click','aim-go','','true','0','8','2')
assert.ok(!job(edge) && edge.some(c=>c[1]==='measureHint' && c[2].includes('Move inward')))
await complete(event('click','aim-go','','true','8','8','2'))
const cleared = ops=>ops.some(c=>c[0]==='text' && c[1]==='readings' && c[2]==='')
const stretched = await complete(event('click','screen'))
assert.ok(!cleared(stretched.ops))
assert.equal(sampleAtCenter(stretched.ops),77)
const before = await complete(event('click','before'))
assert.ok(before.ops.some(c=>c[1]==='inspection' && c[2]==='hidden' && c[3]==='true'))
assert.equal(sampleAtCenter((await complete(event('click','before'))).ops),77)
event('click','tab-light')
assert.ok(!cleared((await complete(event('change','number-2','0.5','true'))).ops))
await complete(event('click','screen'))
await complete(event('click','auto'))
assert.match(event('click','save').find(c=>c[0]==='download')[2],/develop=0.0,1.0,0.5,/)
event('click','tab-process')
const crop = width=>event('click','add','','true','crop','','RGGB','0','0',width,'8')
assert.ok(!job(crop('5000')))
const cut = crop('10')
assert.match(job(cut)[5],/crop=0,0,10,8/)
const cropped = await complete(cut)
assert.ok(cleared(cropped.ops))
assert.ok(cropped.ops.some(c=>c[1]==='inspection' && c[2]==='hidden' && c[3]==='true'))
const restored = await complete(event('click','revision-1'))
assert.equal(restored.bytes.byteLength,17*17*4)
const chooseBayer = event('change','tool','debayer')
assert.ok(chooseBayer.some(c=>c[0]==='prop' && c[1]==='bayer' && c[3]==='auto'))
assert.match(job(event('click','add','','true','debayer','','BGGR'))[5],/debayer=BGGR/)
event('click','cancel')
event('files','recipe','50','bad.ssf','25','0')
const invalidScript = event('read','50','mirrorx\nload other.fit')
assert.ok(!job(invalidScript) && invalidScript.some(c=>c[1]==='status' && c[2].includes('Unsupported')))
event('files','recipe','51','crop.ssf','30','0')
const imported = event('read','51','crop 1 2 6 6\nmirrory\nbinxy 2')
assert.match(job(imported)[5],/cropbottom=1,2,6,6\nmirror\nbin=2/)
assert.equal((await complete(imported)).bytes.byteLength,36)
{
  const saved = () => event('click','save').find(c=>c[0]==='download')[2]
  const before = saved()
  const load = (id,source) => {
    event('files','recipe',id,'signed.SSF',String(source.length),'0')
    return event('read',id,source)
  }
  const ops = load('52','requires 1.4.6\nrotate 90 -nocrop\nneg\nthresh 0 65535')
  assert.match(job(ops)[5],/rotate=270\ninvert\nthreshlo=0\nthreshhi=65535/)
  await complete(ops)
  const after = saved()
  for (const [id,bad] of [['53','neg\nsave result'],['54','rotate 90'],['55','neg\nthresh 6 6']]) {
    const refusal = load(id,bad)
    assert.ok(!job(refusal) && refusal.some(c=>c[1]==='status' && c[2].includes('Unsupported')))
    assert.equal(saved(),after)
  }
  await complete(event('click','undo'))
  assert.equal(saved(),before)
  await complete(event('click','redo'))
  assert.equal(saved(),after)
}
// A reversible night match must preserve both a compatible pin and a prior exclusion.
handle = w.ui_open()
event('init')
let validation = event('files','multi','21','evening.fit','8640','1','22','morning.fit','8640','2','23','later.fit','8640','3')
for (const [date,night] of [['2024-02-29','2024-02-29'],['2024-03-01','2024-02-29'],['2024-03-01','2024-03-01']]) {
  const obs = ['M42',date,'Ha','60','camera','120','32x32','-10',night]
  validation = event('done',job(validation)[1],'','[32,32,1,0,0,0,1,0,1,0]\n'+JSON.stringify(obs)+'\nL\n'+JSON.parse(originalList)[4][0])
}
event('change','groupByDate','night')
event('click','pin-22')
event('change','include-21','false')
const manifest = () => JSON.parse(event('click','saveList').find(c=>c[0]==='download')[2])
const prior = manifest()
assert.deepEqual(prior[2],['off','on','on'])
event('click','groupOnly')
assert.deepEqual(manifest()[2],['on','on','off'])
assert.equal(manifest()[0][4],'1')
event('click','undoMatch')
assert.deepEqual(manifest(),prior)
event('click','nights')
event('change','include-22','false')
const manual = manifest()
event('click','undoMatch')
assert.deepEqual(manifest(),manual)
// A flat candidate exists, but its smaller readout cannot calibrate this group.
handle = w.ui_open()
event('init')
let nightSet = event('files','multi','61','blue.fit','8640','1','62','late.fit','8640','2','63','wrong.fit','8640','3')
for(const [role,date,grid] of [['L','2026-05-12','full'],['L','2026-05-13','full'],['F','2026-05-13','small']]) {
  const obs = ['M 101',date,'V','300','sq33','0.79',grid,'5','2026-05-12']
  nightSet = event('done',job(nightSet)[1],'','[32,32,1,0,0,0,1,0,1,0]\n'+JSON.stringify(obs)+'\n'+role+'\n'+JSON.parse(originalList)[4][0])
}
event('change','groupByDate','night')
event('click','pin-62')
const beforeNight=manifest()
const matchedNight=event('click','groupOnly')
assert.ok(matchedNight.some(c=>c[1]==='groupResult' && c[2]==='No matching flats · 2 lights'))
assert.deepEqual(manifest()[2],['on','on','offF'])
assert.ok(event('click','undoMatch').some(c=>c[1]==='groupResult' && c[2]===''))
assert.deepEqual(manifest(),beforeNight)
// A matching dark on a date with no eligible lights is a shared candidate
// only. A light without a UTC clock cannot enter a timed night by accident.
handle = w.ui_open()
event('init')
let many = event('files','multi','71','one.fit','8640','1','72','two.fit','8640','2',
  '73','absent.fit','8640','3','74','no-time.fit','8640','4','75','near.fit','8640','5')
for(const [role,date,night] of [['L','2026-05-12','2026-05-12'],['L','2026-05-13','2026-05-12'],
  ['D','2026-05-14','2026-05-14'],['L','2026-05-13',''],['D','2026-05-13','2026-05-12']]) {
  const obs = ['M 101',date,'B','300','sq33','0.79','full','5',night]
  many = event('done',job(many)[1],'','[32,32,1,0,0,0,1,0,1,0]\n'+JSON.stringify(obs)+'\n'+role+'\n'+JSON.parse(originalList)[4][0])
}
event('change','groupByDate','night')
event('click','pin-72')
const beforeMany=manifest()
event('click','nights')
assert.deepEqual(manifest()[2],['on','on','offD','off','onD'])
assert.equal(manifest()[0][4],'1')
event('click','undoMatch')
assert.deepEqual(manifest(),beforeMany)
event('change','groupByDate','date')
event('click','nights')
assert.deepEqual(manifest()[2],['on','on','offD','on','onD'])
event('change','groupByDate','all')
event('click','nights')
assert.deepEqual(manifest()[2],['on','on','onD','on','onD'])
console.log('Blood editor and worker integration tests passed')

// A cold start must never make the sample outrank a local observing session.
function startSample(){
  handle = w.ui_open()
  const init = event('init')
  const request = init.find(c=>c[0]==='fetch')[1]
  const read = event('fetched',request,'90','Orion.jpg','29','1')
  assert.equal(job(read)[1],'read')
  return read
}
const readingSample = startSample()
assert.ok(readingSample.some(c=>c[1]==='bar' && c[2]==='inert' && c[3]==='false'))
const earlyStack = event('click','stack')
assert.ok(earlyStack.some(c=>c[0]==='stop'))
assert.ok(earlyStack.some(c=>c[1]==='review' && c[2]==='hidden' && c[3]==='false'))
assert.equal(job(event('files','multi','91','a.ppm','29','1','92','b.ppm','29','2'))[4],'91')
const openingSample = await complete(startSample())
assert.equal(job(openingSample.ops)[1],'open')
const earlyOpen = event('files','pick','93','my.ppm','29','3')
assert.ok(earlyOpen.some(c=>c[0]==='release' && c[1]==='90'))
assert.equal(job(earlyOpen)[4],'93')
assert.ok(event('files','pick','94','other.ppm','29','4').some(c=>c[0]==='release' && c[1]==='94'))
handle = w.ui_open()
const late = event('init').find(c=>c[0]==='fetch')[1]
event('click','stack')
assert.ok(event('fetched',late,'95','Orion.jpg','29','1').some(c=>c[0]==='release' && c[1]==='95'))
assert.ok(!event('error',late).some(c=>c[1]==='status'))
console.log('Cold-start priority tests passed')
handle = w.ui_open()
event('init')
const compressedRead = await complete(event('files','pick','96','field.ha.FITS.FZ',String(fz.size),'1'))
assert.match(job(compressedRead.ops)[5],/auto$/)
await complete(compressedRead.ops)
assert.ok(event('click','export').some(c=>c[1]==='filename' && c[3]==='field.ha-edited'))
event('change','source','original')
const compressedDownload = event('submit','exportForm','','true','manual.fit.fz','4','original','93')
assert.ok((await complete(compressedDownload)).ops.some(c=>c[0]==='binary' && c[1]==='manual.fits'))

// An excluded corrupt file still needs an identity, without a preview.
handle=w.ui_open()
event('init')
event('click','stack')
const unordered=event('files','multi','121','good.ppm','29','1','122','broken.fit','3','2')
const pendingBroken=await complete(unordered)
const brokenFile=new Blob(['bad'])
assert.equal(job(pendingBroken.ops)[4],'122')
await assert.rejects(complete(pendingBroken.ops,brokenFile))
const afterError=event('done',job(pendingBroken.ops)[1],'Unknown file format or codec error.','')
assert.equal(job(afterError)[1],'sourceKey')
await complete(afterError,brokenFile)
event('change','include-122','false')
const savedBroken=event('click','saveList').find(c=>c[0]==='download')
assert.ok(savedBroken,'Save a selection with an excluded corrupt file')
const badRecord=JSON.parse(savedBroken[2])
assert.deepEqual(badRecord[2],['on','off'])
assert.equal(badRecord[4].length,2)
assert.notEqual(badRecord[4][1],badRecord[4][0])
assert.equal(badRecord[4][1],'485216adbab98d719346a0c6755e88ff5f84bdae31063cd986ce730544374bcf')

{
// Preserve every row in a full-night list. Large jobs must go through the
// bounded adapter only for explicitly supported operations, with no silent
// switch to a different alignment method on retry.
handle=w.ui_open()
event('init')
event('click','stack')
const fullNight=Array.from({length:420},(_,i)=>[String(i+1),'light-'+i+'.fit','4354560',String(i+1)]).flat()
let scan=event('files','multi',...fullNight)
assert.equal(scan.filter(c=>c[0]==='release').length,0)
let seen=0
while(job(scan)){
  const request=job(scan)
  assert.equal(request[4],String(++seen))
  const metadata='[1688,1288,1,1,2,0,1,0,1,1,4,0.2,0.5,0.3,1,1,0]'
  scan=event('done',request[1],'',metadata+'\n[]\nL\n'+'a'.repeat(64))
}
assert.equal(seen,420)
event('change','align','shift')
event('click','pin-401')
const pinned=job(event('click','integrate'))
assert.equal(pinned[3],'bm_ranges')
assert.equal(pinned[4].split(',')[0],'401')
assert.match(pinned[5],/^mean,shift\nverify=/)
event('click','cancel')
const largeReport=job(event('click','alignmentReport'))
assert.equal(largeReport[3],'bm_ranges')
assert.equal(largeReport[4],pinned[4])
assert.equal(largeReport[6],'8')
assert.ok(+largeReport[9]>=420*256)
event('click','cancel')
const unaligned=event('change','align','off')
assert.ok(unaligned.some(c=>c[1]==='stackCount' && /420 of 420/.test(c[2])))
assert.ok(unaligned.some(c=>c[1]==='integrate' && c[2]==='disabled' && c[3]==='false'))
const largeStack=job(event('click','integrate'))
assert.equal(largeStack[3],'bm_ranges')
assert.equal(largeStack[4].split(',').length,420)
assert.equal(+largeStack[10],16777216)
assert.equal(largeStack[5],'mean,off\nverify='+'a'.repeat(64*420))
assert.ok(event('progress','stack','Measuring flats · 30%').some(c=>c[1]==='status' && /30%/.test(c[2])))
assert.ok(event('click','cancel').some(c=>c[0]==='stop'))
assert.equal(event('progress','stack','Stale').length,0)
assert.equal(job(event('click','integrate'))[4],largeStack[4])
event('done','stack','Read failed','')
const skyPin=event('change','method','weighted')
assert.ok(skyPin.some(c=>c[1]==='reviewAlignment' && c[2]==='No alignment'))
assert.ok(skyPin.some(c=>c[1]==='reviewMethod' && c[2]==='Noise weighted'))
assert.ok(skyPin.some(c=>c[1]==='stackSummary' && c[2]==='aria-label' && c[3]==='Change stack settings, No alignment, Noise weighted'))
assert.ok(skyPin.some(c=>c[1]==='reference' && c[2]==='Pinned reference · light-400.fit'))
for (const [id,attr,value] of [['bestRef','disabled','false'],['pin-401','hidden','false'],
  ['showResiduals','hidden','true'],['alignmentReport','hidden','true']]) {
  assert.ok(skyPin.some(c=>c[1]===id && c[2]===attr && c[3]===value),id)
}
assert.ok(skyPin.some(c=>c[1]==='residualHint' && !c[2]))
assert.ok(skyPin.some(c=>c[1]==='settingsHint' && /reference light/.test(c[2])))
assert.ok(event('click','pin-401').some(c=>c[1]==='reference' && c[2]==='Automatic reference · light-0.fit'))
assert.ok(event('click','pin-401').some(c=>c[1]==='reference' && c[2]==='Pinned reference · light-400.fit'))
const largeWeighted=job(event('click','integrate'))
assert.equal(largeWeighted[3],'bm_ranges')
assert.equal(largeWeighted[4],pinned[4])
assert.equal(largeStack[4].split(',')[0],'1')
assert.equal(largeWeighted[5],'weighted,off\nverify='+'a'.repeat(64*420))
event('click','cancel')
event('change','method','drizzle')
assert.ok(!job(event('click','integrate')))
event('change','method','mean')
assert.equal(job(event('click','integrate'))[4],largeStack[4])
event('click','cancel')
console.log('Full night roster, explicit alignment choice and retry passed')

}

// Session files from large rosters must fit through Restore as well as Save.
{
  handle=w.ui_open()
  event('init')
  event('click','stack')
  const labels=Array.from({length:513},(_,i)=>[String(i+1),'camera-'+String(i)+'-'+
    'calibration&night-'.repeat(11)+'.fits','3500000',String(i+1)]).flat()
  let check=event('files','multi',...labels)
  assert.equal(check.filter(c=>c[0]==='release').length,1)
  let count=0
  while(job(check)){
    const command=job(check)
    count++
    check=event('done',command[1],'','[1200,1200,1,1,0,0,1,0,1,1]\n[]\nL\n'+'a'.repeat(64))
  }
  assert.equal(count,512)
  const list=event('click','saveList').find(c=>c[0]==='download')[2]
  assert.ok(list.length>65536)
  const request=event('files','manifest','700','set.bmoon',String(list.length),'1')
  assert.ok(request.some(c=>c[0]==='read'&&c[1]==='700'))
  assert.ok(job(event('read','700',list)))
  const oversize=event('files','manifest','701','too-big.bmoon','4194305','1')
  assert.ok(oversize.some(c=>c[0]==='release'&&c[1]==='701'))
  console.log('Long session restore passed',list.length)
}

// Filtering by exposure length is independent of target/date matching.
// Protect earlier edits, including manual exclusions and calibration roles.
{
  handle=w.ui_open()
  event('init')
  event('click','stack')
  const rows=['50','60.0001','60','60.0','60','','20','0.5']
  let commands=event('files','multi',...rows.flatMap((_,i)=>[String(i+1),'t'+i+'.fit','6000',String(i+1)]))
  const inspected=(i,role='L')=>'[100,100,1,1,1,0,1,0,1,1]\n'+
    JSON.stringify(['',i>2?'2026-03-02':'2026-03-01','Ha',rows[i],'','','camera','','2026-03-01'])+
    '\n'+role+'\n'+'a'.repeat(64)
  for(const [i,role] of [...'LLLLLDBF'].entries()){
    commands=event('done',job(commands)[1],'',inspected(i,role))
  }
  event('click','pin-1')
  event('change','include-5','false')
  event('change','include-7','false')
  const change=event('click','pickframe-3')
  event('done',job(change)[1],'',inspected(2))
  const save=()=>JSON.parse(event('click','saveList').find(c=>c[0]==='download')[2])
  const prior=save()
  const cut=event('click','duration')
  assert.ok(cut.some(c=>c[1]==='groupResult' && /2 lights/.test(c[2])))
  const next=save()
  assert.deepEqual(next[2],['off','off','on','on','off','onD','offB','onF'])
  assert.deepEqual(next[0].slice(3,5),['2','2'])
  event('click','duration')
  event('click','undoMatch')
  assert.deepEqual(save(),prior)
  event('change','role','L')
  event('change','include-6','false')
  const before=save()
  event('click','duration')
  assert.equal(save()[2][5],'offD')
  event('click','undoMatch')
  assert.deepEqual(save(),before)
  // The missing time on row 6 is harmless for a dark. Changing that
  // excluded row to Light must leave it out until explicitly included.
  let select=event('click','pickframe-6')
  event('done',job(select)[1],'',inspected(5,'D'))
  event('change','role','L')
  select=event('click','pickframe-3')
  event('done',job(select)[1],'',inspected(2))
  const unknown=save()
  event('click','duration')
  assert.equal(save()[2][5],'off')
  event('click','undoMatch')
  assert.deepEqual(save(),unknown)
  event('change','include-6','true')
  const invalid=save()
  const error=event('click','duration')
  assert.ok(error.some(c=>c[1]==='status' && /exposure time/.test(c[2])))
  assert.deepEqual(save(),invalid)
  console.log('Reversible light duration and pin restoration passed')
}

// New control pass: structured tool options, icon actions, global history
// controls and the four-frame Orion sample loader.
{
  handle = w.ui_open()
  event('init')
  const stackFetch = event('click','sampleStack').find(c=>c[0]==='fetch')
  assert.ok(stackFetch)
  assert.deepEqual(stackFetch.slice(2),[
    '/orion-stack-1.jpg','Orion-1.jpg','/orion-stack-2.jpg','Orion-2.jpg',
    '/orion-stack-3.jpg','Orion-3.jpg','/orion-stack-4.jpg','Orion-4.jpg'
  ])
  const emptyFetch = event('click','emptySampleStack').find(c=>c[0]==='fetch')
  assert.ok(emptyFetch && emptyFetch[2] === '/orion-stack-1.jpg')
  const opening = await complete(event('files','pick','1','test.ppm','29','1'))
  await complete(opening.ops)
  event('click','tab-process')
  const sharpen = event('change','tool','sharpen')
  assert.ok(sharpen.some(c=>c[0]==='html' && c[1]==='paramControls' &&
    c[2].includes('id="param0-range"') && c[2].includes('id="param1"')))
  const slider = event('input','param0-range','0.5')
  assert.ok(slider.some(c=>c[0]==='prop' && c[1]==='param' && c[3]==='0.5,1'))
  assert.ok(slider.some(c=>c[0]==='prop' && c[1]==='param0' && c[3]==='0.5'))
  const add = event('click','add','','true','sharpen','0.5,1')
  assert.match(job(add)[5],/sharpen=0\.5,1/)
  const steps = add.find(c=>c[0]==='html' && c[1]==='steps')?.[2] ?? ''
  assert.ok(steps.includes('class="iconButton"') && !/[↑↓×←→]/.test(steps))
  const added = await complete(add)
  assert.ok(added.ops.length > 0)
  const undo = event('click','historyUndo')
  assert.ok(job(undo) && !job(undo)[5].includes('sharpen='))
  const redo = event('click','historyRedo')
  assert.ok(job(redo) && job(redo)[5].includes('sharpen=0.5,1'))
  event('click','cancel')
  const deconv = event('change','tool','deconv')
  assert.ok(deconv.some(c=>c[0]==='html' && c[1]==='paramControls' &&
    c[2].includes('id="param1"') && c[2].includes('type="text"')))
  const fwhm = event('input','param1','auto')
  assert.ok(fwhm.some(c=>c[0]==='prop' && c[1]==='param' && c[3]==='3,auto'))
  console.log('Structured options, icon actions, history controls and sample stack passed')
}

// Stack sample loading from the Stack workspace, sidebar collapse and drag,
// separate history/sample pane and footer guide.
{
  handle = w.ui_open()
  event('init')
  event('resize','main','800','600')
  const stackMode = event('click','stack')
  assert.ok(stackMode.length > 0)
  const emptyStackFetch = event('click','emptySampleStack').find(c=>c[0]==='fetch')
  assert.ok(emptyStackFetch && emptyStackFetch[2] === '/orion-stack-1.jpg')
  const footerFetch = event('click','sampleStack').find(c=>c[0]==='fetch')
  assert.ok(footerFetch && footerFetch[2] === '/orion-stack-1.jpg')
  const closed = event('click','sidebarToggle')
  assert.ok(closed.some(c=>c[0]==='attr' && c[1]==='main' && c[2]==='data-sidebar' && c[3]==='closed'))
  assert.ok(closed.some(c=>c[0]==='attr' && c[1]==='sidebarToggle' && c[2]==='aria-expanded' && c[3]==='false'))
  const opened = event('click','sidebarToggle')
  assert.ok(opened.some(c=>c[0]==='attr' && c[1]==='main' && c[2]==='data-sidebar' && c[3]==='open'))
  assert.ok(opened.some(c=>c[0]==='attr' && c[1]==='sidebarToggle' && c[2]==='aria-expanded' && c[3]==='true'))
  const dragStart = event('pointerdown','reviewSidebarHandle','7','800','300','0.5','0.5')
  assert.ok(dragStart.some(c=>c[0]==='style' && c[1]==='main' && c[2]==='--sidebar' && c[3]==='360.0px'))
  const dragMove = event('pointermove','reviewSidebarHandle','7','760','300','0.5','0.5')
  assert.ok(dragMove.some(c=>c[0]==='style' && c[1]==='main' && c[2]==='--sidebar' && c[3]==='400.0px'))
  event('pointerup','reviewSidebarHandle','7','760','300','0.5','0.5')
  const narrowStart = event('pointerdown','reviewSidebarHandle','8','800','300','0.5','0.5')
  assert.ok(narrowStart.some(c=>c[0]==='style' && c[1]==='main' && c[2]==='--sidebar' && c[3]==='400.0px'))
  const narrowMove = event('pointermove','reviewSidebarHandle','8','1200','300','0.5','0.5')
  assert.ok(narrowMove.some(c=>c[0]==='style' && c[1]==='main' && c[2]==='--sidebar' && c[3]==='280.0px'))
  const wideMove = event('pointermove','reviewSidebarHandle','8','100','300','0.5','0.5')
  assert.ok(wideMove.some(c=>c[0]==='style' && c[1]==='main' && c[2]==='--sidebar' && c[3].startsWith('440.')))
  event('pointerup','reviewSidebarHandle','8','100','300','0.5','0.5')
  console.log('Stack workspace sample, sidebar and footer guide passed')
}
