// Run from the checkout after make web. Only the listed public manifests are
// accepted. Keep real input bytes outside the checkout and the Pages tree.
import {createHash} from 'node:crypto'
import {createReadStream,openAsBlob} from 'node:fs'
import {readFile} from 'node:fs/promises'
import path from 'node:path'
import assert from 'node:assert/strict'
import {execute} from '../build/site/host/task.mjs'

const [which,root,expected,modulePath='build/site/engine.wasm',align='off',reportPath]=process.argv.slice(2)
assert.ok(align==='off'||align===(which==='holomon'?'similarity':'shift'))
const registered=align!=='off'
const rgb=which==='whirlpool'
if(rgb)assert.ok(registered)
assert.ok(['holomon','ls-her','whirlpool'].includes(which))
const her=which==='ls-her'
const manifest=JSON.parse(await readFile('tracking/'+which+'.json','utf8'))
const rows=her ? manifest.filter(r=>r.split!=='control').map(r=>[r.id+'.fits.fz',r.sha256,r.role]) : manifest
const files=[], roles=[]
for(const [file,sha,role,,,duration] of rows){
  const filename=path.join(root,file)
  const hash=createHash('sha256')
  for await (const chunk of createReadStream(filename)) hash.update(chunk)
  assert.equal(hash.digest('hex'),sha)
  if(role==='Light Frame' && duration!==60) continue
  if(registered && file==='hatp16b-275.fit') continue
  roles.push(role[0])
  files.push(await openAsBlob(filename))
}
assert.equal(files.length,her?52:rgb?43:registered?367:368)
if(registered){
  const first=her?1:roles.indexOf('L')
  assert.equal(roles[first],'L')
  files.unshift(files.splice(first,1)[0])
  roles.unshift(roles.splice(first,1)[0])
}
const pixels=her?2400*2400:rgb?3056*2048*3:1688*1288
const compiled=await WebAssembly.compile(await readFile(modulePath))
// Equivalent to inspecting one file at a time in the editor. Measure
// integration separately, including the second pass before reduction.
const keys=[]
for (const file of files) {
  const inspected=await execute(compiled,{files:[file],symbol:'bm_run',argument:'source-key',
    a:0,b:0,header:8192,capacity:0})
  assert.match(inspected.message,/^[0-9a-f]{64}$/)
  keys.push(inspected.message)
}
if(rgb){
  // Keep the real archive controls in order until each has been diagnosed.
  assert.equal(roles.join(''),'L'.repeat(41)+'BF')
  for(const n of [43,42]){
    assert.equal(files.length,n)
    for(const report of [false,true]){
      const argument=(report?'':'mean,')+align+','+roles.join('')+'\nverify='+keys.join('')
      await assert.rejects(execute(compiled,{files,symbol:'bm_ranges',argument,ranges:16777216,
        a:report?8:4,b:93,header:8192,capacity:4*pixels+8*1024*1024}),
        new RegExp('Input '+n+' .*ISOSPEED'))
    }
    files.pop()
    keys.pop()
    roles.pop()
  }
  console.log('Original M51 flat and bias refused. Retrying all 41 lights.')
}
const argument='mean,'+align+','+roles.join('')+(her?',median:median:median:night':'')+'\nverify='+keys.join('')
const start=performance.now()
let memory,total=0,peakBatch=0,batches=0,largest=0,reads=0,limit=0
// Observe the actual memory at the Wasm boundary without changing the engine.
const instantiate=WebAssembly.instantiate
WebAssembly.instantiate=async module=>{
  const instance=await instantiate(module)
  memory=instance.exports.memory
  return instance
}
const arrayBuffer=Blob.prototype.arrayBuffer
Blob.prototype.arrayBuffer=function(){
  assert.ok(this.size<=16777216)
  peakBatch=Math.max(peakBatch,this.size)
  total+=this.size
  batches++
  return arrayBuffer.call(this)
}
const slice=Blob.prototype.slice
Blob.prototype.slice=function(a,b){
  assert.ok(a>=0 && a<b && b<=this.size)
  reads++
  largest=Math.max(largest,b-a)
  return slice.call(this,a,b)
}
const log=[]
let result
try {
  result=await execute(compiled,{files,symbol:'bm_ranges',argument,ranges:16777216,
    a:4,b:93,header:8192,capacity:4*pixels+8*1024*1024},note=>{
      log.push(note)
      if(performance.now()-limit>5000){ console.log(note,memory.buffer.byteLength);limit=performance.now() }
    })
} finally {
  WebAssembly.instantiate=instantiate
  Blob.prototype.slice=slice
  Blob.prototype.arrayBuffer=arrayBuffer
}
const elapsed=(performance.now()-start)/1000
const hash=createHash('sha256').update(new Uint8Array(result.bytes)).digest('hex')
console.log({which,align,checked:rows.length,selected:files.length,elapsed,linear:memory.buffer.byteLength,
  rssKiB:process.resourceUsage().maxRSS,total,reads,batches,largest,peakBatch,sha256:hash})
assert.ok(log.some(s=>s.includes('Checking originals')))
assert.ok(log.some(s=>s.includes('Stacking')))
if(!her&&!rgb)assert.ok(log.some(s=>s.includes('Measuring flats')))
const ref=await readFile(expected)
assert.equal(hash,createHash('sha256').update(ref).digest('hex'))
assert.ok(Buffer.from(result.bytes).equals(ref))
assert.ok(memory.buffer.byteLength<(rgb?512:256)*1024*1024)
if(registered) {
  assert.ok(log.some(s=>s.includes('Registering')))
  if(!rgb)assert.ok(log.some(s=>s.includes('Building masters')))
  const lights=files.filter((_,i)=>roles[i]==='L')
  const ids=keys.filter((_,i)=>roles[i]==='L')
  const csv=await execute(compiled,{files:lights,symbol:'bm_ranges',argument:align+'\nverify='+ids.join(''),
    ranges:16777216,a:8,b:0,header:8192,capacity:8192+lights.length*512})
  assert.ok(Buffer.from(csv.bytes).equals(await readFile(reportPath)))
  console.log('Exact CSV including reference',lights.length,'lights',csv.bytes.byteLength,'bytes')
  const adjacent=await readFile(expected.replace(/\.fit$/,'.csv'))
  if(rgb) {
    assert.equal(files.length,41)
    assert.equal(lights.length,files.length)
    assert.ok(Buffer.from(csv.bytes).equals(adjacent))
  } else {
    const corrected=await execute(compiled,{files,symbol:'bm_ranges',argument:argument.slice('mean,'.length),
      ranges:16777216,a:8,b:0,header:8192,capacity:8192+lights.length*512})
    assert.ok(Buffer.from(corrected.bytes).equals(adjacent))
    assert.ok(!Buffer.from(corrected.bytes).equals(Buffer.from(csv.bytes)))
    console.log('Exact calibrated CSV',lights.length,'lights',corrected.bytes.byteLength,'bytes')
  }
}
