// Test the build-time conversion independently of the image engine.
import assert from 'node:assert/strict'
import wabt from 'wabt'
import {link} from './static-calls.mjs'
const tools = await wabt()
const source = `(module
  (type (func (param i32) (result i32)))
  (type (func (param f32) (result f32)))
  (func (type 0) local.get 0 i32.const 5 i32.add)
  (func (type 1) local.get 0 f32.neg)
  (func (type 0) local.get 0 i32.const 3 i32.mul)
  (table 4 4 funcref)
  (elem (i32.const 1) func 0 1 2)
  (func (export "integer") (param i32 i32) (result i32)
    local.get 0 local.get 1 call_indirect (type 0))
  (func (export "real") (param f32 i32) (result f32)
    local.get 0 local.get 1 call_indirect (type 1))
)`
function binary(text) {
  const m = tools.parseWat('test.wat',text)
  try {
    m.validate()
    return m.toBinary({}).buffer.slice()
  } finally { m.destroy() }
}
const original = binary(source)
for (const bytes of [original,link(tools,original)]) {
  const {instance} = await WebAssembly.instantiate(bytes)
  const {integer,real} = instance.exports
  assert.equal(integer(21,1),26)
  assert.equal(integer(21,3),63)
  assert.equal(real(2.5,2),-2.5)
  for (const index of [0,2,4,-1]) assert.throws(()=>integer(1,index),WebAssembly.RuntimeError)
  for (const index of [0,1,3,4,-1]) assert.throws(()=>real(2,index),WebAssembly.RuntimeError)
}
const empty = binary('(module (func (export "start")))')
assert.deepEqual(link(tools,empty),empty)
for (const invalid of [
  source.replace('(table 4 4', '(func) (table 4 4').replace('func 0 1 2','func 0 1 3'),
  source.replace('(table 4 4', '(func (param i32) (result i32 i32) i32.const 0 i32.const 1) (table 4 4').replace('func 0 1 2','func 0 1 3'),
  source.replace('(table 4 4', '(table 1 funcref) (table 4 4').replace('(elem (i32.const 1) func','(elem (table 1) (i32.const 1) func'),
  source.replace('(type (func (param f32)', '(type (func (param i32) (result i32))) (type (func (param f32)').replace('(type 1)','(type 2)').replace('call_indirect (type 1)','call_indirect (type 2)'),
  source.replace('(table 4 4','(table (export "exposed") 4 4'),
  source.replace('(table 4 4','(table 4 5'),
  source.replace('(elem (i32.const 1)','(elem (i32.const 0)'),
  source.replace('(table 4 4','(func i32.const 0 ref.null func table.set 0) (table 4 4'),
]) {
  const validWasm = binary(invalid)
  assert.throws(()=>link(tools,validWasm),/Unexpected worker module layout/)
}
console.log('Verified fixed-table dispatch, type and bounds traps, unsupported layouts')
