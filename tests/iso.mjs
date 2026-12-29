// Compare the core and both worker paths using the directory from iso.py.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {execute} from '../build/site/host/task.mjs'

const [root]=process.argv.slice(2)
const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
const images=new Map(), hashes=new Map()
for(const name of ['first','second','dark','wrong','flat','bias','high','duplicate','summed','unknown','invalid3']){
  const file=new Blob([await readFile(join(root,name+'.fit'))])
  const reply=await execute(wasm,{files:[file],symbol:'bm_run',argument:'source-key',
    a:0,b:0,header:8192,capacity:0})
  assert.match(reply.message,/^[0-9a-f]{64}$/)
  images.set(name,file)
  hashes.set(name,reply.message)
}
const expected=await readFile(join(root,'master.fit'))
for(const ranges of [false,true]){
  const run=async(names,roles,report=false)=>{
    const files=names.map(n=>images.get(n))
    const argument=(report?'similarity':'mean,off')+','+roles+'\nverify='+names.map(n=>hashes.get(n)).join('')
    const data=await execute(wasm,{files,symbol:ranges?'bm_ranges':'bm_run',
      a:report?8:4,b:93,ranges:ranges?16777216:0,header:8192,capacity:1048576,argument})
    return Buffer.from(data.bytes)
  }
  const good=['first','second','dark','flat','bias']
  for(const report of [false,true]){
    for(const bad of ['wrong','duplicate','invalid3']){
      await assert.rejects(run(good.with(2,bad),'LLDFB',report),/Input 3 .*ISOSPEED/)
    }
    await assert.rejects(run(good.with(4,'high'),'LLDFB',report),/Input 5 .*ISO 1600 differs from 200.*ISOSPEED/)
    await assert.rejects(run(['first','second','summed','bias'],'LLDB',report),/Input 4 .*ISOSPEED/)
  }
  for(const name of ['dark','unknown']){
    assert.deepEqual(await run(good.with(2,name),'LLDFB'),expected)
  }
  console.log(ranges?'Range':'Memory','ISO errors and signed master agree')
}
