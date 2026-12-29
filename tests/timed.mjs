// Run after tests/timed.py --keep. Check both file paths and stale reviews.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {execute} from '../browser-host/task.mjs'

const root=process.argv[2]
const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
const file=async name=>new Blob([await readFile(join(root,name+'.fit'))])
const files=await Promise.all([0,1,2,3].map(i=>file('light'+i)))
const key=async f=>(await execute(wasm,{files:[f],symbol:'bm_run',
  a:0,b:0,header:8192,capacity:0,argument:'source-key'})).message
async function stack(list,settings,ranges,reviewed=list,a=4){
  const wanted=ranges?'verify='+(await Promise.all(reviewed.map(key))).join(''):''
  const result=await execute(wasm,{files:list,symbol:ranges?'bm_ranges':'bm_run',
    a,b:93,ranges:ranges?16777216:0,header:8192,capacity:1048576,
    argument:settings+'\n'+wanted})
  return Buffer.from(result.bytes)
}
const timed='track-utc:12:-6'
const follow=timed+':35:70'
for(const ranges of [false,true]){
  const order=await stack([await file('pedestal'),await file('grid'),await file('grid')],
    'mean,track:0:0,DLL',ranges)
  assert.deepEqual(order,await readFile(join(root,'grid-out.fit')),'registered RGB row order')
  for(const [name,mode,alignment,list] of [
    ['ordinal','mean','track:10:-5'],['timed','mean',timed],['follow','mean',follow],
    ['missed','mean',timed,[files[0],...files.slice(2)]],
    ['median','median',timed],['refine','median',follow]]){
    const data=await stack(list||files,mode+','+alignment,ranges)
    assert.deepEqual(data,await readFile(join(root,name+'.fit')),name)
  }
  for(const [name,flag] of [['timed',timed],['ordinal','track:10:-5']]){
    for(const ref of [false,true])for(const cal of [false,true]){
      const list=cal?[await file('bias'),...files]:files
      const method=flag+(ref?':35:70':'')+(cal?',BLLLL':'')
      const expected=name+(ref?'-follow':'')+(cal?'-cal':'')+'.csv'
      assert.deepEqual(await stack(list,method,ranges,list,8),await readFile(join(root,expected)),expected)
    }
  }
  await assert.rejects(stack(files,'off',ranges,files,8))
  for(const cal of [false,true]){
    const list=cal?[await file('bias'),...files]:files
    const flag='track:1e-12:-0.31984204067751243'+(cal?',BLLLL':'')
    const data=await stack(list,flag,ranges,list,8)
    assert.deepEqual(data,await readFile(join(root,'precise.csv')))
  }
  const lost=files.with(2,await file('lost'))
  await assert.rejects(stack(lost,follow,ranges,lost,8),/Light 3 .*target/)
  if(ranges)await assert.rejects(stack(lost,follow,ranges,files,8),/changed after review/i)
  const corrected=await stack([files[0],await file('bias'),...files.slice(1)],'mean,'+timed+',LBLLL',ranges)
  assert.deepEqual(corrected,await readFile(join(root,'calibrated.fit')))
  for(const name of ['bad0','bad9','double-DATE-OBS','double-TIME-OBS','zero']){
    const list=files.with(2,await file(name))
    await assert.rejects(stack(list,'mean,'+timed,ranges),/Light 3 .*UTC/)
    if(ranges)await assert.rejects(stack(list,'mean,'+timed,ranges,files),/changed after review/i)
  }
  await assert.rejects(stack(files.with(2,await file('lost')),'mean,'+follow,ranges),/Light 3 .*target/)
  await assert.rejects(stack(files,'mean,track-utc:12:-6:35',ranges))
  assert.deepEqual(await stack(files,'mean,'+timed,ranges),await readFile(join(root,'timed.fit')))
  console.log(ranges?'Range':'Memory','matched native ordinal, elapsed, refinement and gap tests. Refusal and retry passed.')
}
