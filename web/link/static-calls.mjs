// Build tool for the pinned, import-free Blood worker module. Some iOS
// WebContent processes failed during function table initialization. The
// fixed linker table needs no mutable state. Lower its calls offline.
// Use WABT's normalized, unfolded assembly. Reject other module shapes
// instead of making assumptions about future compiler output.
import {readFile,writeFile} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import wabt from 'wabt'

function requireShape(ok) {
  if (!ok) throw Error('Unexpected worker module layout. Review the static call pass.')
}

function dispatch(index,signature,slots,functions) {
  const {params,result} = signature
  const arity = params.split(' ').length
  const lines = ['  (func $dispatch'+index+' (param '+params+' i32)'+result]
  for (const [k,target] of slots.entries()) {
    // The pinned linker reserves slot zero for null. A null, out-of-range
    // or incompatible index must trap just like the original indirect call.
    if (functions.get(target)!==index) continue
    lines.push('    local.get '+arity,'    i32.const '+(k+1),'    i32.eq','    if')
    for (let i=0;i<arity;i++) lines.push('      local.get '+i)
    lines.push('      call '+target,'      return','    end')
  }
  lines.push('    unreachable)')
  return lines.join('\n')
}

export function link(tools,bytes) {
  const original = new WebAssembly.Module(bytes)
  requireShape(!WebAssembly.Module.imports(original).length)
  requireShape(!WebAssembly.Module.exports(original).some(e=>e.kind==='table'))
  const unit = tools.readWasm(bytes,{readDebugNames:false,simd:true})
  let text
  try { text = unit.toText({foldExprs:false,inlineExport:false}) }
  finally { unit.destroy() }

  // Put the module's closing parenthesis on its own line for a final
  // element segment without a data section.
  requireShape(text.trimEnd().endsWith(')'))
  text = text.trimEnd().slice(0,-1)+'\n)'
  // Match whole instruction lines only. Data literals can contain names
  // of instructions. No other table operations are permitted.
  const table = text.match(/^  \(table .*$/gm)
  const element = text.match(/^  \(elem .*$/gm)
  if (!table && !element) return bytes
  requireShape(table?.length===1 && element?.length===1)
  const match = element[0].match(/^  \(elem \(;0;\) \(i32.const 1\) func ([\d ]+)\)$/)
  requireShape(match)
  const slots = match[1].split(' ')
  const size = slots.length+1
  requireShape(table[0]==='  (table (;0;) '+size+' '+size+' funcref)')
  requireShape(!/^\s*(?:table\.|elem\.|return_call_indirect|(?:return_)?call_ref)/m.test(text))

  const functions = new Map()
  for (const [,id,t] of text.matchAll(/^  \(func \(;(\d+);\) \(type (\d+)\)/gm))
    functions.set(id,t)
  requireShape(slots.every(id=>functions.has(id)))
  const types = new Map()
  for (const [,id,params,result=''] of text.matchAll(/^  \(type \(;(\d+);\) \(func \(param ([a-z0-9 ]+)\)( \(result [a-z0-9]+\))?\)\)$/gm))
    types.set(id,{params,result})
  requireShape(slots.every(id=>types.has(functions.get(id))))
  // With duplicate signatures indices alone cannot test type equality.
  const signatures = [...types.values()].map(({params,result})=>params+result)
  requireShape(new Set(signatures).size===types.size)
  const added = new Map()
  text = text.replace(/^( +)call_indirect \(type (\d+)\)(?=\)?$)/gm,(_,space,id)=>{
    requireShape(types.has(id))
    if (!added.has(id)) added.set(id,dispatch(id,types.get(id),slots,functions))
    return space+'call $dispatch'+id
  })
  requireShape(!/^\s*call_indirect/m.test(text))
  // WABT prints the table after all existing functions. Append the new
  // functions there so no existing index, export or direct call changes.
  requireShape(text.lastIndexOf('\n  (func ')<text.indexOf('\n'+table[0]))
  text = text.replace(/^  \(table .*$/m,()=>[...added.values()].join('\n'))
             .replace(/^  \(elem .*$/m,'')
  const output = tools.parseWat('engine.wat',text,{simd:true})
  try {
    output.validate()
    const result = output.toBinary({}).buffer.slice()
    const module = new WebAssembly.Module(result)
    requireShape(JSON.stringify(WebAssembly.Module.exports(original))===
                 JSON.stringify(WebAssembly.Module.exports(module)))
    return result
  } finally { output.destroy() }
}

if (process.argv[1]===fileURLToPath(import.meta.url)) {
  const tools = await wabt()
  const output = link(tools,await readFile(process.argv[2]))
  await writeFile(process.argv[3],output)
}
