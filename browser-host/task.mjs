// Binary cdylib adapter. Request = length-prefixed files, UTF-8 argument,
// two uint32s. Response = null-terminated header and optional binary body.
export async function execute(module, {files, symbol, argument, a, b, header, capacity}) {
  const size = files.reduce((total, f) => total + f.size + 4, 0)
  const {exports: w} = await WebAssembly.instantiate(module)
  const alloc = n => w.blood_alloc(n, 16) >>> 0
  const data = alloc(size)
  let pos = data
  for (const file of files) {
    const bytes = await file.arrayBuffer()
    new DataView(w.memory.buffer).setUint32(pos, bytes.byteLength, true)
    new Uint8Array(w.memory.buffer, pos + 4, bytes.byteLength).set(new Uint8Array(bytes))
    pos += 4 + bytes.byteLength
  }
  const text = new TextEncoder().encode(argument)
  const cmd = alloc(text.length)
  new Uint8Array(w.memory.buffer, cmd, text.length).set(text)
  const out = alloc(header + capacity)
  const n = w[symbol](data, size, cmd, text.length, a, b, out, header + capacity) >>> 0
  const message = new TextDecoder().decode(new Uint8Array(w.memory.buffer, out, header)).split('\0')[0]
  if (!n) throw Error(message || 'Operation failed.')
  if (capacity && n > capacity) throw RangeError()
  const bytes = capacity ? w.memory.buffer.slice(out + header, out + header + n) : null
  return {message, bytes}
}

if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) {
  const cache = new Map()
  self.onmessage = async ({data}) => {
    try {
      if (!cache.has(data.url)) cache.set(data.url, await WebAssembly.compileStreaming(fetch(data.url)))
      const result = await execute(cache.get(data.url), data)
      self.postMessage(result, result.bytes ? [result.bytes] : [])
    } catch (e) {
      self.postMessage({error: e instanceof WebAssembly.RuntimeError || e instanceof RangeError
        ? 'Browser resource limit reached. Try smaller files.' : e.message})
    }
  }
}
