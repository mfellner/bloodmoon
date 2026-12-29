// One verified 61.65 MP detector from tracking/lco-night.json. Use Node 22+.
import {execute} from '../browser-host/task.mjs'
import {readFile} from 'node:fs/promises'
import {openAsBlob} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const input=await openAsBlob(process.argv[2]+'/100512263.fits.fz')
const manifest=JSON.parse(await readFile('tracking/lco-night.json')).find(r=>r.id===100512263)
const hash=createHash('sha256');for await(const c of input.stream())hash.update(c)
assert.equal(hash.digest('hex'),manifest.sha256)
const m=await WebAssembly.compile(await readFile(process.argv[3]||'build/site/engine.wasm'))
let largest=0,bytes=0,n=0,mem
const prior=WebAssembly.instantiate
WebAssembly.instantiate=async mod=>{const w=await prior(mod);mem=w.exports.memory;return w}
const call={size:input.size,slice(start,end){n++;const length=end-start;largest=Math.max(largest,length);bytes+=length;return input.slice(start,end)}}
const start=performance.now()
const result=await execute(m,{symbol:'bm_ranges',files:[call],argument:'inspect\nauto',a:16,b:93,header:8192,capacity:16777216,ranges:16777216})
const meta=JSON.parse(result.message.split('\n')[0])
assert.deepEqual(meta.slice(0,3),[9600,6422,1])
assert.equal(result.message.split('\n')[2],'L')
assert.deepEqual([meta[10],...meta.slice(14,15),meta[16]],[61694,510,0])
console.log('meta',meta,'role',result.message.split('\n')[2])
const shape=result.message.split('\n')[5]
console.log({shape,n,bytes,largest,seconds:(performance.now()-start)/1000,wasm:mem.buffer.byteLength,peakRSS:process.resourceUsage().maxRSS*1024})
assert.ok(largest<=16777216&&mem.buffer.byteLength<268435456)
assert.deepEqual(JSON.parse(shape),[1920,1285])
assert.deepEqual(JSON.parse(result.message.split('\n')[6]),[0,34,9576,6388])
assert.equal(result.bytes.byteLength,1920*1285*4)
console.log('preview SHA',createHash('sha256').update(Buffer.from(result.bytes)).digest('hex'))
