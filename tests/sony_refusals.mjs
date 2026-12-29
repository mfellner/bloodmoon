// All range operations that consume a detector must reject the source.
// A byte digest by itself is not evidence that the file can be decoded.
import assert from 'node:assert/strict'
import {openAsBlob} from 'node:fs'
import {readFile} from 'node:fs/promises'
import {execute} from '../browser-host/task.mjs'

const [modulePath, input, kind] = process.argv.slice(2)
const wasm = await WebAssembly.compile(await readFile(modulePath))
const file = await openAsBlob(input)
const MiB = 2 ** 20
const run = (a, argument) => execute(wasm, {
  files:[file], symbol:'bm_ranges', argument, a, b:93, header:8192,
  capacity:a===19 ? MiB : 16*MiB, ranges:16*MiB, stream:a===19 ? 256*MiB : 0
})
const {message:key} = await run(18,'source-key')
assert.match(key,/^[a-f0-9]{64}$/)
for (const [command, label] of [[17,'probe\nauto'],[16,'inspect\nauto'],[19,'linear\nverify='+key]]) {
  const message = kind==='oversize'
    ? 'Open a single-plane image up to 64 MP and 256 MiB or use Mac.'
    : 'Check the Sony RAW file. Use an uncompressed 14-bit ILCE mosaic.'
  await assert.rejects(run(command,label), {message})
}
