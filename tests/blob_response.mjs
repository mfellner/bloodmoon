// Generic binary transport, independent of any file format or application.
import assert from 'node:assert/strict'
import {execute} from '../browser-host/task.mjs'

const options = {files:[new Blob([Uint8Array.of(12)])],symbol:'part',argument:'',
  a:0,b:0,header:120,capacity:4,ranges:256,stream:8}
const reply = (at,bytes,total=6)=>({at,bytes,total})
const source = [reply(0,[5,6,7]),reply(3,[8,9,10])]
const saved = WebAssembly.instantiate
try {
  // Protocol fault injection only. Full reductions use a real linked engine.
  async function run(chunks, finish=1, job={}) {
    let calls=0, next=1024
    const memory=new WebAssembly.Memory({initial:1})
    WebAssembly.instantiate = async ()=>({exports:{
      memory, blood_alloc(n){ const base=next; next+=n;return base },
      part_open(){return 42},
      part(handle,data,size,cmd,len,a,b,out,capacity) {
        assert.equal(handle,42)
        assert.equal(size,calls===0?4:0)
        if (calls===1) memory.grow(1)
        const c=chunks[calls++]
        if(!c) {
          new Uint8Array(memory.buffer,out,4).set(new TextEncoder().encode(finish?'done':'fail'))
          return finish
        }
        const table=new DataView(memory.buffer,out,12)
        for(const [i,n] of [c.at,c.bytes.length,c.total].entries())table.setUint32(4*i,n,true)
        new Uint8Array(memory.buffer,out+options.header,c.bytes.length).set(c.bytes)
        return 0xfffffffe
      }
    }})
    return execute({}, {...options,...job})
  }
  const {message,bytes}=await run(source)
  assert.equal(message,'done')
  assert.ok(bytes instanceof Blob)
  assert.deepEqual([...new Uint8Array(await bytes.arrayBuffer())],[5,6,7,8,9,10])
  await assert.rejects(run(source,0),/fail/)
  await assert.rejects(run(source.slice(0,1),0),/fail/)
  for(const [parts,n=1,override={}] of [
    [[]], [[source[0]]], [[source[0],reply(3,[8])]], [[source[0],source[0]]], [[reply(0,[])]],
    [[reply(0,[1,2,3,4,5])]], [[reply(0,[1],0)]], [[reply(0,[1],9)]],
    [[source[0],reply(3,[1,2,3,4])]], [[source[0],reply(3,[1],4)]],
    [[source[0],reply(4,[8,9])]], [source,2], [source,1,{stream:0}],
    [source,1,{stream:2**32}], [source,1,{header:11}], [source,1,{ranges:0}]
  ])await assert.rejects(run(parts,n,override),RangeError)
  console.log('Streamed bytes verified. Incomplete, overlapping, stale, oversized and failed responses rejected.')
} finally { WebAssembly.instantiate=saved }
