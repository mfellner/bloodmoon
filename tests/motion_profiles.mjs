// Match generated plates and, when provided, the archived motion report.
// Run in a local checkout after building. Files are read in detector order.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import {openAsBlob} from 'node:fs'
import {join} from 'node:path'
import {execute} from '../browser-host/task.mjs'

const [directory,planes,motion,elliptic]=process.argv.slice(2)
const wasm=await WebAssembly.compile(await readFile('build/site/engine.wasm'))
const hash=data=>createHash('sha256').update(data).digest('hex')
const open=name=>openAsBlob(join(directory,name+'.fit'))
const keys=new WeakMap()
async function inputKey(file){
  if(!keys.has(file)){
    const {message}=await execute(wasm,{files:[file],symbol:'bm_run',
      a:0,b:0,header:8192,capacity:0,argument:'source-key'})
    assert.match(message,/^[0-9a-f]{64}$/)
    keys.set(file,message)
  }
  return keys.get(file)
}
async function task(files,ranges,option,report=true){
  const wanted=[]
  for(const file of files)wanted.push(await inputKey(file))
  const result=await execute(wasm,{files,symbol:ranges?'bm_ranges':'bm_run',
    a:report?8:4,b:93,ranges:ranges?16777216:0,header:8192,capacity:1048576,
    argument:(report?'':'mean,')+option+'\nverify='+wanted.join('')})
  return Buffer.from(result.bytes)
}

const method='track-utc:0.6:-0.3:64:56'
for(const key of ['narrow','broad']){
  const files=await Promise.all(Array.from({length:32},(_,i)=>open(key+String(i).padStart(2,'0'))))
  for(const ranges of [false,true]){
    const csv=await task(files,ranges,method)
    const native=await readFile(join(directory,key+'.csv'))
    assert.equal(hash(csv),hash(native),key+' positions')
    const master=await task(files,ranges,method,false)
    const expected=await readFile(join(directory,key+'-mean.fit'))
    assert.equal(hash(master),hash(expected),key+' mean')
    for(const bad of ['hot_cluster','near_broad','near_noisy','flat_2','streak','outside']){
      const pair=[files[0],await open(bad)]
      await assert.rejects(task(pair,ranges,method),/Light 2 .*target/)
      await assert.rejects(task(pair,ranges,method,false),/Light 2 .*target/)
    }
    console.log(key,ranges?'range':'memory','32 positions and mean matched. Ambiguity checks passed.')
  }
}
if(planes||motion){
  assert.ok(planes&&motion)
  const audit=JSON.parse(await readFile(join(planes,'audit.json')))
  const trial=JSON.parse(await readFile(join(motion,'motion.json')))
  const inputs=new Map()
  for(const row of audit.images){
    const path=join(planes,String(row.id)+'.fit')
    assert.equal(hash(await readFile(path)),row.planes.SCI.sha256)
    inputs.set(row.id,await openAsBlob(path))
  }
  for(const [name,item] of Object.entries(trial.trials)){
    const files=item.ids.map(id=>inputs.get(id))
    for(const [key,record] of Object.entries(item.methods)){
      const mode=record.option.slice(2).replace('=',':').replaceAll(',',':')
      if(record.status!==0){
        await assert.rejects(task(files,true,mode),new RegExp('Light '+record.failed_light+' .*target'))
        console.log(name,key,'refusal matched',record.failed_light)
        continue
      }
      const bytes=await task(files,true,mode)
      const csv=await readFile(join(motion,name+'-'+key+'.csv'))
      assert.equal(hash(csv),record.csv)
      assert.equal(hash(bytes),record.csv,name+' '+key)
      console.log(name,key,files.length,'rows identical')
    }
  }
}

if(elliptic){
  for(const key of ['elliptic','wings']){
    const files=await Promise.all(Array.from({length:64},(_,i)=>
      openAsBlob(join(elliptic,key+String(i).padStart(2,'0')+'.fit'))))
    for(const report of [true,false]){
      const bytes=await task(files,true,method,report)
      const reference=await readFile(join(elliptic,key+(report?'.csv':'-mean.fit')))
      assert.equal(hash(bytes),hash(reference),key+(report?' CSV':' mean'))
    }
    console.log(key,'64 positions and mean matched in the range engine')
  }
}
