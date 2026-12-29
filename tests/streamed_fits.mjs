// Exercise a real range engine and the browser's opaque output transport.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {execute} from '../browser-host/task.mjs'

const wasm=await WebAssembly.compile(await readFile(process.argv[2]||'build/site/engine.wasm'))
const job={symbol:'bm_ranges',a:14,b:93,header:8192,capacity:1048576,
  ranges:16777216,stream:268435456}
function fits(w,h,at,more={}) {
  const values={SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:w,NAXIS2:h,...more}
  const text=Object.entries(values).map(([k,v])=>((k.padEnd(8)+'= '+v.toString().padStart(20)).padEnd(80))).join('')
  const header=(text+'END').padEnd(2880)
  const data=Buffer.alloc(Math.ceil((w*h*4)/2880)*2880)
  for(let i=0;i<w*h;i++)data.writeFloatBE(at(i),4*i)
  return new Blob([header,data])
}

const w=1537,h=287,n=w*h
const a=fits(w,h,i=>i%511-400), b=fits(w,h,i=>18-(i%683)*.25)
const bias=fits(w,h,i=>2+i%4), flat=fits(w,h,i=>80+i%19)
const hash=new WeakMap()
async function key(file) {
  if(!hash.has(file))hash.set(file,(await execute(wasm,{files:[file],symbol:'bm_run',
    argument:'source-key',a:0,b:0,header:8192,capacity:0})).message)
  return hash.get(file)
}
let reads=0, peak=0
async function stack(files,settings='mean,off',options={},expected=files) {
  const argument=settings+'\nverify='+(await Promise.all(expected.map(key))).join('')
  const source=files.map(f=>({size:f.size,slice(start,end) {
    assert.ok(start>=0&&start<end&&end<=f.size)
    peak=Math.max(peak,end-start)
    reads++
    return f.slice(start,end)
  }}))
  return execute(wasm,{...job,...options,files:source,argument})
}
for(const [command,files] of [['mean,off',[a,b]],['median,off',[a,b,flat]],
    ['mean,off,LLBF,median:median:median',[a,b,bias,flat]],
    ['sigma,off',[a,b,flat]],['rejection,off',[a,b,flat]]]) {
  const original=await stack(files,command,{a:4,stream:0,capacity:4*n+8192})
  const result=await stack(files,command)
  assert.ok(result.bytes instanceof Blob)
  assert.deepEqual(JSON.parse(result.message),[w,h,1,result.bytes.size])
  const actual=Buffer.from(await result.bytes.arrayBuffer())
  assert.deepEqual(actual,Buffer.from(original.bytes))
  if(command==='mean,off')for(let i=0;i<n;i++){
    assert.equal(actual.readFloatBE(2880+i*4),(i%511-400+18-(i%683)*.25)/2)
  }
}
assert.ok(peak<=job.ranges && reads>20)
await assert.rejects(stack([a,b],'mean,off',{capacity:64}))
await assert.rejects(stack([a,b],'mean,off',{stream:1048576}),RangeError)
await assert.rejects(stack([b,a],'mean,off',{},[a,b]),/changed after review/i)
await assert.rejects(stack([a,b,bias,bias],'mean,off,LLBF,median:median:median'))
await assert.rejects(stack([a,b],'mean,similarity'))
await assert.rejects(stack([a,b],'weighted,off'))
let interrupted=false
const changed={size:a.size,slice(start,end) {
  if(start>500000 && start<1500000){
    interrupted=true
    return new Blob([a.slice(start,end-1),Uint8Array.of(0xbb)])
  }
  return a.slice(start,end)
}}
await assert.rejects(stack([changed,b],'mean,off',{},[a,b]),/changed after review/i)
assert.ok(interrupted)
assert.ok((await stack([a,b])).bytes instanceof Blob)
console.log('Streamed FITS agrees byte for byte for five reductions. Late changes, bad flat and short outputs rejected.')

// Trim only on request, in original detector coordinates. The pretrimmed
// reference uses the ordinary full-frame operation before calibration.
const grid={TRIMSEC:"'[6:1530,5:285]'",CCDSUM:"'1 1'",ROWORDER:"'TOP-DOWN'"}
const command='mean,off,LLBF,median:median:median'
const edges='trimsec=8,2,7,5'
const exposed=[fits(w,h,i=>i%511-400,grid),fits(w,h,i=>18-(i%683)*.25,grid),
  fits(w,h,i=>2+i%4,grid),fits(w,h,i=>i%w<13?0:80+i%19,grid)]
const trimmed=[]
for(const file of exposed){
  const done=await execute(wasm,{files:[file],symbol:'bm_run',argument:'mean,off\n'+edges,
    a:4,b:93,header:8192,capacity:n*4+16384})
  trimmed.push(new Blob([done.bytes]))
}
const precise=await stack(trimmed,command)
await assert.rejects(stack(exposed,command),/flat/i)
await assert.rejects(stack(exposed,command+'\ntrimsec=0,0,0,0'),/flat/i)
const integrated=await stack(exposed,command+'\n'+edges)
assert.deepEqual(JSON.parse(integrated.message).slice(0,3),[1510,274,1])
assert.deepEqual(Buffer.from(await integrated.bytes.arrayBuffer()),Buffer.from(await precise.bytes.arrayBuffer()))
for(const bad of ['trimsec=1525,0,0,0','trimsec=0,0,1','trimsec=1.5,0,0,0','trimsec=-1,0,0,0','crop=6,5,11,11']){
  await assert.rejects(stack(exposed,command+'\n'+bad))
}
await assert.rejects(stack([a,b],'mean,off\n'+edges))
const shifted=fits(w,h,i=>i%511,{...grid,TRIMSEC:"'[7:1531,5:285]'"})
await assert.rejects(stack([exposed[0],shifted],'mean,off\n'+edges))
await assert.rejects(stack(exposed,command+'\n'+edges,{a:4,stream:0,capacity:4*n+8192}))
const slender=await stack(exposed.slice(0,2),'mean,off\ntrimsec=99,9,1425,4')
assert.deepEqual(JSON.parse(slender.message).slice(0,3),[1,268,1])
const col=Buffer.from(await slender.bytes.arrayBuffer())
for(let y=0;y<268;y++){
  const i=(13+y)*w+104
  assert.equal(col.readFloatBE(2880+4*y),(i%511-400+18-(i%683)*.25)/2)
}
console.log('Explicit detector margins agree with separate preparation. Rejected bad borders, different grids and missing sections.')
