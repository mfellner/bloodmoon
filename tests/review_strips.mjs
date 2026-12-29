// Compare the real strip reader with the original whole-frame path below 12 MP.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {execute} from '../browser-host/task.mjs'
const engine=await WebAssembly.compile(await readFile(process.argv[2]||'build/site/engine.wasm'))
const limit=16*1024*1024
const w=2579,h=449
const header=Buffer.from(Object.entries({SIMPLE:'T',BITPIX:-32,NAXIS:2,NAXIS1:w,NAXIS2:h,
  OBSTYPE:"'EXPOSE'",INSTRUME:"'Control'",'DATE-OBS':"'2024-08-31T23:59:37.125'",EXPTIME:45,
  TRIMSEC:"'[6:2504,7:419]'"})
  .map(([k,v])=>(k.padEnd(8)+'= '+String(v).padStart(20)).padEnd(80)).join('').concat('END').padEnd(2880))
const data=Buffer.alloc(Math.ceil(w*h*4/2880)*2880)
for(let i=0;i<w*h;i++)data.writeFloatBE((i*71)%1149/16-12,i*4)
for(let y=12;y<h-5;y+=21)for(let x=14;x<w-8;x+=25){
  const at=(y*w+x)*4
  data.writeFloatBE(2500,at)
  data.writeFloatBE(400,at+4)
  data.writeFloatBE(100,at-4)
}
const file=new Blob([header,data])
let reads=0,largest=0
const ranges={size:file.size,slice(start,end) {
  assert.ok(start>=0&&start<end&&end<=file.size)
  reads++
  largest=Math.max(largest,end-start)
  return file.slice(start,end)
}}
const packed=(a,argument,capacity=0)=>execute(engine,{files:[file],symbol:'bm_run',
  a,b:93,header:8192,argument,capacity})
const scan=(a,argument,capacity=0,stream=0,f=ranges)=>execute(engine,{files:[f],
  symbol:'bm_ranges',a,b:93,header:8192,argument,capacity,ranges:limit,stream})
const before=(await packed(0,'inspect\n')).message.split('\n')
const checked=(await scan(15,'inspect\n')).message.split('\n')
assert.deepEqual(checked.slice(0,4),before.slice(0,4))
assert.ok(JSON.parse(checked[0])[10]>100)
assert.equal((await scan(18,'source-key')).message,before[3])
for(const mode of [15,16,17]){
  assert.equal((await scan(mode,'probe\nauto',limit)).message,'packed')
}
const mosaic=new Blob([Buffer.from(header.toString().replace('END',"BAYERPAT= 'RGGB'".padEnd(80)+'END').slice(0,2880)),data])
// A single Bayer overview must never be treated as a mono stack input.
// Check its independent original export, including negative values and phase.
assert.equal((await scan(16,'probe\nauto',limit,0,mosaic)).message,'packed')
const bayer=(await scan(16,'inspect\nauto',limit,0,mosaic)).message.split('\n')
assert.equal(bayer[4],'overview-bayer')
assert.notEqual(bayer[3],before[3])
const identity=(await scan(18,'source-key',0,0,mosaic)).message
assert.equal(bayer[3],identity)
const sensor=await scan(19,'linear\nverify='+identity,1048576,268435456,mosaic)
const bytes=Buffer.from(await sensor.bytes.arrayBuffer())
assert.match(bytes.toString('ascii',0,2880),/BAYERPAT\s*=\s*'RGGB'/)
assert.ok(data.subarray(0,w*h*4).equals(bytes.subarray(2880,2880+w*h*4)))
await assert.rejects(scan(19,'linear\nverify='+before[3],1048576,268435456,mosaic),/changed after review/i)
await assert.rejects(execute(engine,{files:[mosaic,mosaic],symbol:'bm_ranges',a:14,b:93,header:8192,
  argument:'mean,off\nverify='+identity+identity,capacity:1048576,ranges:limit,stream:268435456}),/mono FITS/)
for(const tag of ["BAYERPAT= 'RGBX'","BAYERPAT= 'RGGB'".padEnd(80)+"BAYERPAT= 'BGGR'"]) {
  const damaged=new Blob([Buffer.from(header.toString().replace('END',tag.padEnd(160)+'END').slice(0,2880)),data])
  await assert.rejects(scan(16,'inspect\nauto',limit,0,damaged),/header/i)
}
const preview=await scan(16,'inspect\nauto',limit)
const lines=preview.message.split('\n')
assert.deepEqual(lines.slice(0,4),before.slice(0,4))
const shape=[Math.ceil(w/2),Math.ceil(h/2)]
assert.deepEqual(JSON.parse(lines[5]),shape)
assert.deepEqual(JSON.parse(lines[6]),[5,6,2499,413])
assert.equal(checked[6],lines[6])
assert.equal(preview.bytes.byteLength,shape[0]*shape[1]*4)
await assert.rejects(scan(17,'view\nauto\nverify='+'a'.repeat(64),limit),/changed after review/i)
const read=await scan(17,'view\nauto\nverify='+before[3],limit)
assert.deepEqual(JSON.parse(read.message.split('\n')[0]),JSON.parse(before[0]).slice(0,10))
assert.equal(JSON.parse(read.message.split('\n')[1]).length,384)
assert.deepEqual(Buffer.from(read.bytes),Buffer.from(preview.bytes))
const original=await packed(4,'mean,off\n',w*h*4+16384)
const exported=await scan(19,'linear\nverify='+before[3],1048576,268435456)
assert.deepEqual(Buffer.from(await exported.bytes.arrayBuffer()),Buffer.from(original.bytes))
assert.deepEqual(JSON.parse(exported.message),[w,h,1,original.bytes.byteLength])
await assert.rejects(scan(19,'linear\nverify='+'a'.repeat(64),1048576,268435456),/changed after review/i)
await assert.rejects(scan(16,'inspect\nnegative',limit))
await assert.rejects(scan(16,'inspect\nauto',48))
await assert.rejects(scan(16,'inspect\nauto',limit,0,file.slice(0,4000)))
const mark={size:file.size,slice(start,end) {
  if(start>0 && end<file.size) return new Blob([file.slice(start,end-1),Uint8Array.of(0xeb)])
  return file.slice(start,end)
}}
await assert.rejects(scan(15,'inspect\n',0,0,mark),/changed after review/i)
assert.ok(reads>10&&largest<=limit)
console.log('Full-resolution strip quality, metadata, overview, cancellation-safe linear bytes and failure controls OK')
