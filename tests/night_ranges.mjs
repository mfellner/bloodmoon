// Run from the checkout after make web. Only the two public manifests are
// accepted. Keep real input bytes outside the checkout and the Pages tree.
import {createHash} from 'node:crypto'
import {createReadStream,openAsBlob} from 'node:fs'
import {readFile} from 'node:fs/promises'
import path from 'node:path'
import assert from 'node:assert/strict'
import {execute} from '../build/site/host/task.mjs'

const [which,root,expected,modulePath='build/site/engine.wasm']=process.argv.slice(2)
assert.ok(['holomon','ls-her'].includes(which))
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
  roles.push(role[0])
  files.push(await openAsBlob(filename))
}
assert.equal(files.length,her?52:368)
const pixels=her ? 2400*2400 : 1688*1288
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
const argument='mean,off,'+roles.join('')+(her?',median:median:median:night':'')+'\nverify='+keys.join('')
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
console.log({which,checked:rows.length,selected:files.length,elapsed,linear:memory.buffer.byteLength,
  rssKiB:process.resourceUsage().maxRSS,total,reads,batches,largest,peakBatch,sha256:hash})
assert.ok(log.some(s=>s.includes('Checking originals')))
assert.ok(log.some(s=>s.includes('Stacking')))
if(!her)assert.ok(log.some(s=>s.includes('Measuring flats')))
const ref=await readFile(expected)
assert.equal(hash,createHash('sha256').update(ref).digest('hex'))
assert.ok(Buffer.from(result.bytes).equals(ref))
assert.ok(memory.buffer.byteLength<256*1024*1024)
