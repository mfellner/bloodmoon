// Run with the directory from guide_recovery.py. Compare both worker
// entry points on every generated field. Never read a user's exposures.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {openAsBlob} from 'node:fs'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {execute} from '../build/site/host/task.mjs'

const [root]=process.argv.slice(2)
const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
const hash=bytes=>createHash('sha256').update(new Uint8Array(bytes)).digest('hex')
const file=name=>openAsBlob(join(root,name+'.fit'))
const good=await Promise.all([0,1,2,3].map(i=>file('light'+i)))
const bad=await file('other')
const repeated=await file('repeat')
const keys=new Map()
for(const image of [...good,bad,repeated]){
  const result=await execute(wasm,{files:[image],symbol:'bm_run',argument:'source-key',
    a:0,b:0,header:8192,capacity:0})
  assert.match(result.message,/^[0-9a-f]{64}$/)
  keys.set(image,result.message)
}
for(const ranges of [false,true]){
  const run=async(files,report)=>{
    const argument=(report?'':'mean,')+'similarity\nverify='+files.map(f=>keys.get(f)).join('')
    const data=await execute(wasm,{files,symbol:ranges?'bm_ranges':'bm_run',
      a:report?8:4,b:93,ranges:ranges?16777216:0,header:8192,capacity:2097152,argument})
    return hash(data.bytes)
  }
  for(const [name,files] of [['symmetric',[repeated,repeated]],['unrelated',[good[0],bad]]]){
    assert.equal(await run(files,true),hash(await readFile(join(root,name+'.csv'))))
    await assert.rejects(run(files,false),/^Error: registration=2\nNo reliable star signal\./)
  }
  assert.equal(await run(good,true),hash(await readFile(join(root,'current.csv'))))
  assert.equal(await run(good,false),hash(await readFile(join(root,'mean.fit'))))
  console.log(ranges?'Range':'Memory','matched similarity CSV, refusals and signed FITS')
}
