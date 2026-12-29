// The same large mosaic must survive raw review, streamed FITS and reopen.
// Run only with a previously verified original and its CLI reference.
import {execute} from '../browser-host/task.mjs'
import {readFile} from 'node:fs/promises'
import {openAsBlob} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'

const [input, originalSHA, reference, modulePath='build/site/engine.wasm'] = process.argv.slice(2)
const raw = await openAsBlob(input)
const master = await openAsBlob(reference)
const wasm = await WebAssembly.compile(await readFile(modulePath))
const sha = async blob => {
  const h = createHash('sha256')
  for await (const bytes of blob.stream()) h.update(bytes)
  return h.digest('hex')
}
assert.equal(await sha(raw), originalSHA)
const expected = await sha(master)
const MiB=2**20
let heap=0, maximum=0, reads=0, total=0
const instantiate=WebAssembly.instantiate
WebAssembly.instantiate = async m => {
  const w = await instantiate(m)
  heap = w.exports.memory
  return w
}
async function run(input, a, argument, change=false) {
  let scanned=0, changed=false
  const replacement=change ? new Uint8Array(await input.slice(-1).arrayBuffer()) : null
  if (change) replacement[0]^=1
  const source={size:input.size, slice(start,end) {
    reads++
    total+=end-start
    assert.ok(start>=0 && end>start && end<=input.size && end-start<=16*MiB)
    const bytes=input.slice(start,end)
    if (change && scanned>=input.size && end===input.size && !changed) {
      // Change only the last word in the final strip during the output pass.
      changed=true
      return new Blob([bytes.slice(0,-1),replacement])
    }
    scanned+=end-start
    return bytes
  }}
  const job={files:[source],symbol:'bm_ranges',argument,a,b:93,header:8192,
    capacity:a===19?MiB:16*MiB, ranges:16*MiB, stream:a===19?256*MiB:0}
  try {
    return await execute(wasm,job)
  } finally {
    if (change) assert.ok(changed, 'last strip not reached')
    maximum=Math.max(maximum,heap.buffer.byteLength)
    assert.ok(maximum<256*MiB)
  }
}
try {
  const opened=await run(raw,17,'probe\nauto')
  const rows=opened.message.split('\n')
  assert.deepEqual(JSON.parse(rows[0]).slice(0,3),[6048,4024,1])
  assert.equal(rows[4],'overview-bayer')
  assert.match(rows[3],/^[a-f0-9]{64}$/)
  assert.deepEqual(JSON.parse(rows[5]),[2016,1342])
  assert.equal(opened.bytes.byteLength,2016*1342*4)
  const key=rows[3]
  assert.equal((await run(raw,18,'source-key')).message,key)
  const inspect=await run(raw,16,'inspect\nauto')
  const report=inspect.message.split('\n')
  assert.equal(report[4],rows[4])
  assert.equal(report[3],key)
  assert.deepEqual(JSON.parse(report[6]),[12,12,6000,4000])
  assert.ok(Buffer.from(opened.bytes).equals(Buffer.from(inspect.bytes)))
  const recipe='linear\nverify='+key
  await assert.rejects(run(raw,19,recipe,true),/changed|again|original/i)
  await assert.rejects(run(raw,19,recipe.slice(0,-1)+(key.endsWith('0')?'1':'0')),/changed|again|original/i)
  const out=await run(raw,19,recipe)
  assert.ok(out.bytes instanceof Blob)
  assert.deepEqual(JSON.parse(out.message),[6048,4024,1,master.size])
  assert.equal(await sha(out.bytes),expected)
  const back=await run(out.bytes,17,'probe\nauto')
  assert.ok(Buffer.from(opened.bytes).equals(Buffer.from(back.bytes)))
  const info=back.message.split('\n')
  assert.equal(info[4],'overview-bayer')
  assert.notEqual(info[3],key)
  const resend=await run(out.bytes,19,'linear\nverify='+info[3])
  assert.equal(await sha(resend.bytes),expected)
  await assert.rejects(run(raw.slice(0,-1),17,'probe\nauto'))
  const damaged=new Blob([raw.slice(0,-1),new Uint8Array([0xff])])
  await assert.rejects(run(damaged,17,'probe\nauto'))
  assert.equal(await sha(raw), originalSHA)
  console.log({expected,maximum,reads,total})
} finally {
  WebAssembly.instantiate=instantiate
}
