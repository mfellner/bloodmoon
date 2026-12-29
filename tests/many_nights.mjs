// Compare the public range-driven WASM entry point to native files.
import assert from 'node:assert/strict'
import {openAsBlob} from 'node:fs'
import {readFile} from 'node:fs/promises'
import {createHash} from 'node:crypto'
import {join} from 'node:path'
import {execute} from '../browser-host/task.mjs'

const [directory,mode] = process.argv.slice(2)
const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
const digest=bytes=>createHash('sha256').update(Buffer.from(bytes)).digest('hex')
const files=[]
for(let day=0;day<10;day++) for(let i=0;i<5;i++)
  files.push(await openAsBlob(join(directory,'group-'+day+'-'+i+'.fit')))
const header=8192
let wanted=''
for(const file of files) {
  wanted+=(await execute(wasm,{files:[file],symbol:'bm_run',argument:'source-key',a:0,b:0,header,capacity:0})).message
}
const alignment=mode==='weighted'?'off':'shift'
const argument=mode+','+alignment+','+'LLBDF'.repeat(10)+',median:median:median:night\nverify='+wanted
const run=(sources,progress)=>execute(wasm,{files:sources,symbol:'bm_ranges',argument,a:4,b:93,header,
  capacity:4*1024*1024+16384,ranges:16777216},progress)
const steps=new Set()
// A master can change after successful review and the full master pass.
// Inject that change on a later read, then retry with the reviewed bytes.
let active=false,changed=false
const late=files.slice(), original=files[7]
late[7]={size:original.size,slice(a,b){
  if(!active)return original.slice(a,b)
  changed=true
  return new Blob([new Uint8Array([0xff]),original.slice(a+1,b)])
}}
await assert.rejects(run(late,value=>{
  if(/^(Measuring sky noise|Registering)/.test(value))active=true
}),/changed after review/i)
assert.ok(changed)
const start=performance.now()
const result=await run(files,value=>steps.add(value.split(' ·')[0]))
const sha=digest(result.bytes)
assert.equal(sha,digest(await readFile(join(directory,mode+'.fit'))))
for(const expected of ['Measuring flats','Building masters',mode==='weighted'?'Measuring sky noise':'Registering','Stacking'])
  assert.ok(steps.has(expected),expected)
console.log(mode,'exact',sha,'milliseconds',Math.round(performance.now()-start))
if(mode==='mean'){
  const csv=await execute(wasm,{files,symbol:'bm_ranges',a:8,b:93,header,ranges:16777216,capacity:1048576,
    argument:'shift,'+'LLBDF'.repeat(10)+',median:median:median:night\nverify='+wanted})
  assert.ok(Buffer.from(csv.bytes).equals(await readFile(join(directory,'report.csv'))))
  console.log('Exact grouped registration report',csv.bytes.byteLength,'bytes')
}
