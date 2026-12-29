// Exercise the real editor and engine through the browser command contract.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {execute} from '../browser-host/task.mjs'
const {instance:{exports:ui}}=await WebAssembly.instantiate(await readFile(process.argv[2]||'build/site/editor.wasm'))
const engine=await WebAssembly.compile(await readFile(process.argv[3]||'build/site/engine.wasm'))
const handle=ui.ui_open(),cap=1024*1024,out=ui.blood_alloc(cap,16)
function send(...parts) {
  const input=Buffer.from(JSON.stringify(parts))
  const addr=ui.blood_alloc(input.length,16)
  new Uint8Array(ui.memory.buffer,addr,input.length).set(input)
  const n=ui.ui_event(handle,addr,input.length,out,cap)
  ui.blood_free(addr,input.length)
  assert.ok(n>0&&n<=cap)
  return JSON.parse(Buffer.from(ui.memory.buffer,out,n).toString())
}
const cmd=(list,op,id)=>list.find(c=>c[0]===op&&c[1]===id)
const width=4001,height=3001,n=width*height
function fits(bits,value,w=width,h=height) {
  const cards={SIMPLE:'T',BITPIX:bits,NAXIS:2,NAXIS1:w,NAXIS2:h}
  const header=Object.entries(cards).map(([k,v])=>(k.padEnd(8)+'= '+String(v).padStart(20)).padEnd(80)).join('').concat('END').padEnd(2880)
  const data=Buffer.alloc(Math.ceil(w*h*bits/8/2880)*2880)
  if(bits===8)data.fill(value,0,w*h)
  else data.fill(Buffer.from([0,value]),0,w*h*2)
  return new Blob([header,data])
}
const files=new Map([['1',fits(16,12)],['2',fits(8,24)],['3',fits(16,31,3000,3000)],['4',fits(8,0,3,4)]])
const offer=k=>[k,'control'+k+'.fits',String(files.get(k).size),'100']
async function complete(list,key,mode,allow='') {
  const job=cmd(list,'run',key)
  assert.ok(job,key+' absent')
  const [,,,symbol,keys,argument,a,b,header,capacity,ranges,stream=0]=job
  assert.equal(+a,mode)
  assert.equal(symbol,mode>=14?'bm_ranges':'bm_run')
  if(mode>=14)assert.equal(+ranges,16777216)
  if(mode===14||mode===19)assert.equal(+stream,268435456)
  const result=await execute(engine,{files:keys.split(',').map(k=>files.get(k)),symbol,argument,
    a:+a,b:+b,header:+header,capacity:+capacity,ranges:+ranges,stream:+stream}).catch(err=>{
      if(!allow||!err.message.includes(allow))throw err
      return {message:'',error:err.message}
    })
  const ops=send('done',key,result.error||'',result.message)
  return {ops,...result}
}
send('init')
const first=send('files','pick',...offer('1'))
const started=await complete(first,'read',17)
assert.deepEqual(cmd(started.ops,'paint','canvas'),['paint','canvas','2001','1501'])
assert.match(cmd(started.ops,'text','dimensions')[2],/4001 × 3001/)
assert.deepEqual(cmd(started.ops,'bool','tab-measure').slice(2),['disabled','true'])
assert.ok(!cmd(send('click','tab-measure'),'run','preview'))
assert.ok(!cmd(send('input','range-1','55','true'),'run','preview'))
const original=await complete(send('click','before'),'preview',17)
assert.deepEqual(cmd(original.ops,'paint','canvas'),['paint','canvas','2001','1501'])
const offered=send('click','export')
assert.deepEqual(cmd(offered,'prop','source').slice(2),['value','original'])
assert.doesNotMatch(cmd(offered,'html','format')[2],/TIFF/)
const save=()=>send('submit','exportForm','','','raw','4','original','93')
assert.ok(!cmd(send('submit','exportForm','','','x','4','toned','93'),'run','export'))
const pending=save()
assert.ok(cmd(pending,'run','export'))
const stop=send('click','cancel')
assert.ok(cmd(stop,'stop',''))
assert.ok(!cmd(send('done','export','','[4001,3001,1,48032640]'),'binary','raw.fits'))
send('click','export')
const exported=await complete(save(),'export',19)
assert.ok(cmd(exported.ops,'binary','raw.fits'))
assert.equal(Buffer.from(await exported.bytes.slice(2880,2884).arrayBuffer()).readFloatBE(),12)
const probe=await complete(send('files','pick',...offer('3')),'read',17)
assert.equal(probe.message,'packed')
assert.equal(cmd(probe.ops,'run','read')[3],'bm_run')
send('click','cancel')
const reviewed=await complete(send('files','multi',...offer('1'),...offer('2')),'review',16)
assert.deepEqual(cmd(reviewed.ops,'paint','preview'),['paint','preview','2001','1501'])
const small=await complete(reviewed.ops,'validate',0,'12 MP')
const valid=await complete(small.ops,'validate',15)
assert.match(cmd(valid.ops,'text','stackError')[2],/No alignment/)
assert.equal(cmd(valid.ops,'bool','integrate')[3],'true')
const ready=send('change','align','off')
assert.equal(cmd(ready,'bool','integrate')[3],'false')
const master=await complete(send('click','integrate'),'stack',14)
const retain=master.ops.find(op=>op[0]==='retain')
assert.ok(retain)
files.set(retain[1],master.bytes)
const result=await complete(master.ops,'read',17)
assert.deepEqual(cmd(result.ops,'paint','canvas'),['paint','canvas','2001','1501'])
send('click','saveMaster')
const saved=await complete(save(),'export',19)
assert.equal(saved.bytes.size,master.bytes.size)
for(let i=0;i<saved.bytes.size;i+=1048576){
  const block=Buffer.from(await saved.bytes.slice(i,i+1048576).arrayBuffer())
  assert.deepEqual(block,Buffer.from(await master.bytes.slice(i,i+1048576).arrayBuffer()))
  for(let k=i===0?2880:0;k<block.length&&i+k<2880+4*n;k+=4)assert.equal(block.readFloatBE(k),18)
}
const read=await complete(send('files','pick',...offer('4')),'read',0)
const ordinary=await complete(read.ops,'open',1)
assert.equal(cmd(ordinary.ops,'bool','tab-measure')[3],'false')
assert.equal(cmd(send('click','export'),'prop','source')[3],'edited')
console.log('Large mono editor passed open, view, cancel, small probe, stack, original samples, reopen and ordinary edit controls.')
