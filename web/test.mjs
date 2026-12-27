import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {render} from '../build/site/engine.mjs'
const wasm = await WebAssembly.compile(await readFile('build/site/engine.wasm'))
assert.deepEqual(WebAssembly.Module.imports(wasm), [])
const run = (files, mode, recipe = '', pixels = 6) => render(wasm, {files, mode, recipe, pixels})
const sample = new Blob([await readFile('build/site/orion.jpg')])
const {meta} = await run([sample], 0)
console.log('Orion', meta)
assert.deepEqual(meta.slice(0, 3), [1280,1280,3])
const ppm = x => new Blob(['P6\n3 2\n255\n', Uint8Array.from({length:18}, (_, i) => x+i)])
const a = ppm(10)
const original = await run([a], 1)
assert.equal(original.bytes.byteLength, 24)
const rot = await run([a], 1, 'rotate=270')
assert.deepEqual(rot.meta.slice(0, 2), [2,3])
assert.equal(new Uint8Array(rot.bytes)[0],16)
const master = await run([a,ppm(30)], 4)
assert.equal(new Uint8Array((await run([new Blob([master.bytes])], 1)).bytes)[0],20)
for (const mode of [2,3,4,5]) {
  const result = await run([a], mode, 'mirror\ndevelop=0,1,1,0,1,0,0,0.5,0,1,0,0.25,0.5,0.75')
  const decoded = await run([new Blob([result.bytes])], 1)
  assert.deepEqual(decoded.meta.slice(0,2), [3,2])
  if (mode !== 3) assert.equal(new Uint8Array(decoded.bytes)[0],32)
}
await assert.rejects(run([a],1,'dark=/private/image'))
await assert.rejects(run([new Blob(['corrupt'])],0))
console.log('Web engine smoke tests passed')
