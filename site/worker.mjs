import {render} from './engine.mjs'
let engine
self.onmessage = async ({data}) => {
  try {
    engine ??= WebAssembly.compileStreaming(fetch('./engine.wasm'))
    const result = await render(await engine, data)
    self.postMessage(result, result.bytes ? [result.bytes] : [])
  } catch (e) {
    if (e instanceof TypeError) engine = null
    self.postMessage({error: e instanceof WebAssembly.RuntimeError || e instanceof RangeError
      ? 'This job exceeded browser limits. Try smaller images or fewer frames.' : e.message})
  }
}
