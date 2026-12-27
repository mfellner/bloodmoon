// Fresh linear memory per job lets the browser reclaim the Blood arena,
// including after a failed decode. Only the compiled module is reused.
export async function render(module, {files, recipe = '', mode = 1, quality = 93,
  options = 'mean,off', pixels = 12000000}) {
  const size = files.reduce((total, f) => total + f.size + 4, 0)
  if (!files.length || files.length > 32 || size > 160 * 1024 ** 2)
    throw Error('Select up to 32 files totaling under 160 MiB.')
  if (recipe.length > 32768) throw Error('Recipe too long.')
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
  const text = new TextEncoder().encode(options + '\n' + recipe.trim())
  const cmd = alloc(text.length)
  new Uint8Array(w.memory.buffer, cmd, text.length).set(text)
  const capacity = 1024 + (mode === 0 || mode === 6 ? 0
    : mode === 1 ? 4 * pixels : 12 * pixels + 8 * 1024 ** 2 + 8192)
  const out = alloc(capacity)
  const n = w.bm_run(data, size, cmd, text.length, mode, quality, out, capacity)
  const header = new TextDecoder().decode(new Uint8Array(w.memory.buffer, out, 1024)).split('\0')[0]
  if (!n) throw Error(header || 'Unable to process this image.')
  const meta = JSON.parse(header)
  const bytes = mode === 0 || mode === 6 ? null : w.memory.buffer.slice(out + 1024, out + 1024 + n)
  return {meta, bytes}
}
