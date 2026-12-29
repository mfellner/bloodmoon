// Generic binary cdylib adapter. A job owns its whole instance, including
// the optional range handle. Terminating the worker cancels pending reads.
const more = 0xffffffff, chunk = 0xfffffffe
const uint = n => Number.isInteger(n) && n >= 0 && n <= more

// In range mode, supply the file lengths once. The callee can ask for more
// bytes by writing a count, (file, offset, length) triples and UTF-8 progress
// to the header. Each reply concatenates exactly those ranges in order.
async function exchange(w, job, data, cmd, len, out, progress) {
  const {symbol,files,ranges,header,capacity,a,b} = job
  const context = w[symbol+'_open']()
  let size = files.length*4
  if (!context || size>ranges) throw RangeError()
  const initial = new DataView(w.memory.buffer,data,size)
  files.forEach((f,i)=>initial.setUint32(i*4,f.size,true))
  let previous = '', cursor = 0, emitted = 0, total = 0
  const parts = []
  for (;;) {
    new Uint8Array(w.memory.buffer,out,header).fill(0)
    const n = w[symbol](context,data,size,cmd,len,a,b,out,header+capacity) >>> 0
    if (n === chunk) {
      // Preserve a snapshot before the next call reuses or grows the heap.
      // An error, cancelled worker or missing part must expose no result.
      if (!job.stream) throw RangeError()
      const meta = new DataView(w.memory.buffer,out,12)
      const offset = meta.getUint32(0,true), length = meta.getUint32(4,true)
      const expected = meta.getUint32(8,true)
      if (offset!==emitted || !length || length>capacity || emitted+length>expected ||
          expected>job.stream || (emitted && total!==expected) || parts.length>=65536) throw RangeError()
      total = expected
      parts.push(new Blob([new Uint8Array(w.memory.buffer,out+header,length)]))
      emitted += length
      size = 0
      continue
    }
    if (n !== more) {
      if (!job.stream || !n) return n
      if (n!==1 || !emitted || emitted!==total) throw RangeError()
      const result = new Blob(parts)
      if (result.size!==total) throw RangeError()
      return result
    }
    const response = new DataView(w.memory.buffer,out,header)
    const word = response.getUint32(0,true)
    const advancing = word >= 0x80000000
    const count = advancing ? 0 : word
    const next = advancing ? word - 0x80000000 : 0
    const start = 4+12*count
    if (start>header) throw RangeError()
    const slices = []
    size = 0
    for (let i=4; i<start; i+=12) {
      const file = files[response.getUint32(i,true)]
      const at = response.getUint32(i+4,true)
      const length = response.getUint32(i+8,true)
      size += length
      if (!file || !length || at+length>file.size || size>ranges) throw RangeError()
      slices.push(file.slice(at,at+length))
    }
    const note = decoded(w,out+start,header-start)
    // With no input, require a new message or a strictly increasing
    // cursor. Keep displaying the same label while finer work advances.
    if (!count && (!note || (advancing ? next <= cursor : note === previous))) throw RangeError()
    cursor = next
    if (note && note !== previous) { progress(note); previous = note }
    if (!count) continue
    const bytes = await new Blob(slices).arrayBuffer()
    if (bytes.byteLength !== size) throw Error('Incomplete file read. Select the originals again.')
    new Uint8Array(w.memory.buffer,data,size).set(new Uint8Array(bytes))
  }
}

function decoded(w, address, length) {
  const view = new Uint8Array(w.memory.buffer,address,length)
  const end = view.indexOf(0)
  return new TextDecoder().decode(end<0 ? view : view.subarray(0,end))
}

export async function execute(module, job, progress=()=>{}) {
  const {files,symbol,argument,a,b,header,capacity,ranges=0,stream=0} = job
  if (!uint(stream) || (stream && (!ranges || header<12 || !capacity ||
      capacity>16*1024*1024 || stream>256*1024*1024))) throw RangeError()
  if (![a,b,header,capacity,header+capacity,ranges].every(uint) || !header ||
      ranges>16*1024*1024 || files.some(f=>!f || !uint(f.size))) throw RangeError()
  const size = ranges || files.reduce((total,f)=>total+f.size+4,0)
  if (!uint(size)) throw RangeError()
  const {exports: w} = await WebAssembly.instantiate(module)
  const alloc = n => {
    const address = w.blood_alloc(n,16) >>> 0
    if ((!address && n) || address+n>w.memory.buffer.byteLength) throw RangeError()
    return address
  }
  const data = alloc(size)
  const text = new TextEncoder().encode(argument)
  const cmd = alloc(text.length)
  new Uint8Array(w.memory.buffer,cmd,text.length).set(text)
  const out = alloc(header+capacity)
  let n
  if (ranges) {
    n = await exchange(w,job,data,cmd,text.length,out,progress)
  } else {
    let pos = data
    for (const file of files) {
      const bytes = await file.arrayBuffer()
      if (bytes.byteLength !== file.size) throw Error('Incomplete file read. Select the originals again.')
      new DataView(w.memory.buffer).setUint32(pos,bytes.byteLength,true)
      new Uint8Array(w.memory.buffer,pos+4,bytes.byteLength).set(new Uint8Array(bytes))
      pos += 4+bytes.byteLength
    }
    new Uint8Array(w.memory.buffer,out,header).fill(0)
    n = w[symbol](data,size,cmd,text.length,a,b,out,header+capacity) >>> 0
  }
  const message = decoded(w,out,header)
  if (n instanceof Blob) return {message,bytes:n}
  if (capacity && n>capacity) throw RangeError()
  if (!n) throw Error(message || 'Operation failed.')
  const bytes = capacity ? w.memory.buffer.slice(out+header,out+header+n) : null
  return {message,bytes}
}

if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) {
  let compiled
  self.onmessage = async ({data}) => {
    try {
      if (!compiled || compiled.url !== data.url) compiled = {url:data.url,module:data.module}
      const result = await execute(compiled.module, data, progress=>self.postMessage({progress}))
      self.postMessage(result, result.bytes instanceof ArrayBuffer ? [result.bytes] : [])
    } catch (e) {
      self.postMessage({error: e instanceof WebAssembly.RuntimeError || e instanceof RangeError
        ? 'Browser resource limit reached. Try smaller files.' : e.message})
    }
  }
}
