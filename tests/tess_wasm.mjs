// Compare the worker on stripped fields with the complete CLI FITS stream.
// Run after tests/tess_solve.py, even when its reference accuracy gate fails.
import {execute} from '../browser-host/task.mjs'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'

const [images,db,results]=process.argv.slice(2)
const hash=bytes=>createHash('sha256').update(Buffer.from(bytes)).digest('hex')
const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
const report=JSON.parse(await readFile(join(results,'results.json')))
const inputs=JSON.parse(await readFile(join(images,'stripped.json')))
const bytes=await readFile(db)
assert.equal(hash(bytes),report.index)
assert.ok(report.fields.length>0)
assert.equal(report.fields.length,inputs.length)
const index=new Blob([bytes])
const opts={symbol:'bm_run',b:0,header:8192}
for(const [i,row] of report.fields.entries()){
  const name=row.file
  assert.match(name,/^field\d{2}\.fit$/)
  const data=await readFile(join(images,name))
  assert.equal(name,inputs[i].file)
  assert.equal(hash(data),inputs[i].sha256)
  const img=new Blob([data])
  const begin=performance.now()
  const run=execute(wasm,{...opts,files:[img,index],argument:'mean,off\n',a:10,capacity:0})
  if(row.exit){
    await assert.rejects(run,/No unique sky match/)
    console.log(name,'no identification in either engine')
    continue
  }
  const {message}=await run
  assert.match(message,/^plate=1,/)
  const ms=performance.now()-begin
  assert.ok(message.length<=4096&&!message.includes('\n'))
  const {bytes}=await execute(wasm,{...opts,files:[img],argument:'mean,off\n'+message,
    a:4,capacity:12*2048*2048+8388608})
  const ref=await readFile(join(results,name))
  assert.equal(hash(ref),row.sha256)
  assert.ok(Buffer.from(bytes).equals(ref),name+' FITS mismatch')
  console.log(name,ms.toFixed(2),'ms',message.length,'bytes in history · exact',row.sha256)
}
