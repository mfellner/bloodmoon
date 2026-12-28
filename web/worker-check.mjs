// Exercise the generated host with real WebAssembly.Module structured clones.
// Node supplies a message port in place of the browser WorkerGlobalScope.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {once} from 'node:events'
import {Worker,isMainThread,parentPort,workerData} from 'node:worker_threads'

if (!isMainThread) {
  globalThis.WorkerGlobalScope = class {}
  globalThis.self = new WorkerGlobalScope()
  self.postMessage = (data,transfer)=>parentPort.postMessage(data,transfer)
  globalThis.fetch = ()=>{ throw Error('A worker must receive the compiled module') }
  await import(workerData)
  parentPort.on('message',data=>self.onmessage({data}))
} else {
  const script = new URL('../build/site/host/task.mjs',import.meta.url).href
  const code = await readFile('build/site/engine.wasm')
  const module = await WebAssembly.compile(code)
  const files = [new Blob(['P6\n3 2\n255\n',new Uint8Array(18).fill(42)])]
  const job = {files, symbol:'bm_run',argument:'mean,off\n',a:1,b:93,header:8192,capacity:24}
  const worker = new Worker(new URL(import.meta.url),{workerData:script})
  try {
    // A second job for the same URL can use the existing compiled
    // module while the data and its mutable WebAssembly memory stay fresh.
    for (let i=0;i<3;i++) {
      const next = once(worker,'message',{signal:AbortSignal.timeout(10000)})
      worker.postMessage({...job,url:i===2?'next':'first',module:i===1?undefined:module})
      const [data] = await next
      assert.equal(data.error,undefined)
      assert.deepEqual(JSON.parse(data.message.split('\n')[0]).slice(0,3),[3,2,3])
      assert.deepEqual([...new Uint8Array(data.bytes)],Array(6).fill([42,42,42,255]).flat())
    }
  } finally { await worker.terminate() }
}
