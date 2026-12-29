// Run from the checkout after make web-test. Compare the entire local
// archive group with the independent native plane audit, one file at a time.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {execute} from '../browser-host/task.mjs'

const [directory,split='development',freshAudit,freshReceipts]=process.argv.slice(2)
assert.equal(Boolean(freshAudit),Boolean(freshReceipts))
assert.ok(directory && ['development','validation'].includes(split))
const fingerprint=bytes=>createHash('sha256').update(bytes).digest('hex')
const prefix='tracking/apophis-'+split
const plan=await readFile('tracking/apophis-plan.json')
assert.equal(fingerprint(plan),'b0138bed068ae6824a6210814af4e187661b74884d397b7f9a4b165d2f50fc41')
const rows=Object.values(JSON.parse(plan)).filter(g=>g.split===split).flatMap(g=>g.frames)
assert.equal(rows.length,split==='development'?28:45)
// A new held-out split has no committed receipts on its frozen checkout.
// A supplied audit may only stand in for a missing one or match its images.
const log=JSON.parse(await readFile(freshAudit||prefix+'-audit.json'))
const receipts=await readFile(freshReceipts||prefix+'.json')
if(freshAudit){
  const archived=async p=>readFile(p).catch(err=>{
    if(err.code==='ENOENT')return null
    throw err
  })
  const knownAudit=await archived(prefix+'-audit.json')
  const knownReceipts=await archived(prefix+'.json')
  if(knownAudit)assert.deepEqual(log.images,JSON.parse(knownAudit).images)
  if(knownReceipts)assert.deepEqual(receipts,knownReceipts)
}
assert.equal(fingerprint(receipts),log.receipts)
const ids=JSON.parse(receipts)
assert.deepEqual(ids.map(r=>r.id),rows.map(r=>r.id))
assert.deepEqual(log.images.map(r=>r.id),rows.map(r=>r.id))
const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
const keys=['SCI','BPM','ERR']
let n=0
for(const [i,row] of rows.entries()){
  const data=await readFile(join(directory,row.filename))
  assert.equal(fingerprint(data),ids[i].sha256)
  const files=[new Blob([data])]
  const task=(a,argument)=>execute(wasm,{files,symbol:'bm_run',argument,a,b:0,
    header:8192,capacity:a===11?0:4*3054*2042+1048576})
  const [signature,w,h,...states]=JSON.parse((await task(11,'check')).message)
  const planes=log.images[i].planes
  assert.deepEqual([w,h],['3054','2042'])
  assert.deepEqual(states,keys.map(k=>planes[k].check))
  for(const key of keys){
    const {bytes,message}=await task(12,key+'\n'+signature)
    assert.equal(message,planes[key].check)
    assert.equal(fingerprint(Buffer.from(bytes)),planes[key].sha256,row.id+' '+key)
    n+=planes[key].samples
  }
  console.log(row.id,'all three planes matched')
}
console.log(rows.length*3,'Wasm FITS files matched CLI and checksum state,',n,'samples')
