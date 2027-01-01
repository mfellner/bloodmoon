// Browser bindings for a Blood command buffer. No application state.
// Events and commands are UTF-8 JSON string arrays. Binary data stays out
// of the UI heap. A result buffer is valid only during its completion event.
const by = id => document.getElementById(id)
const revision = new URL(import.meta.url).search
function versioned(path) {
  const url = new URL(path,import.meta.url)
  url.search = revision
  return url.href
}
const encoder = new TextEncoder(), decoder = new TextDecoder()
const files = new Map()
let sequence = 0, worker, active, latest
let send
function warn(e) { e.preventDefault(); e.returnValue = true }
function remember(file) {
  const key = String(++sequence)
  files.set(key, file)
  return [key,file.name,file.size,file.lastModified]
}
function select(id, list) {
  if (list.length) send('files',id,...Array.from(list).flatMap(remember))
}
// Compile the module in the document realm. Only the module crosses to
// the worker. Instances and their mutable heaps belong to individual jobs.
let compiled
async function run(job) {
  if (active) { latest = job; return }
  const ticket = new AbortController()
  active = ticket
  function finish(error='',message='',bytes) {
    if (active !== ticket) return
    active = null
    if (worker) worker.onmessage = worker.onerror = worker.onmessageerror = null
    if (latest) {
      const next = latest
      latest = null
      run(next)
    } else send('done',job.id,error,message,bytes)
  }
  function failed() {
    if (active !== ticket) return
    ticket.abort()
    worker?.terminate()
    worker = null
    finish('Could not start the worker. Try again.')
  }
  try {
    worker ??= new Worker(versioned('./task.mjs'), {type:'module'})
    worker.onmessage = ({data})=>{
      if (active !== ticket) return
      if (data.progress !== undefined) {
        if (!latest) send('progress',job.id,data.progress)
      } else finish(data.error,data.message,data.bytes)
    }
    worker.onerror = worker.onmessageerror = failed
    if (compiled?.url !== job.url) {
      const response = fetch(job.url,{signal:ticket.signal})
      const module = await WebAssembly.compileStreaming(response)
      if (active !== ticket) return
      compiled = {url:job.url,module}
    }
    worker.postMessage({...job,module:compiled.module})
  } catch { failed() }
}
function stop() {
  active?.abort()
  worker?.terminate()
  worker = active = latest = null
}
function download(blob,name) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(()=>URL.revokeObjectURL(a.href),60000)
}
function perform([op,id,x,y,...p], bytes, event) {
  const el = by(id)
  switch(op) {
    case 'guard':
      if (x === 'on') window.addEventListener('beforeunload',warn)
      else window.removeEventListener('beforeunload',warn)
      break
    case 'text': el.textContent = x; break
    case 'html': el.innerHTML = x; break // trusted Blood Web output only
    case 'attr': el.setAttribute(x,y); break
    case 'prop': el[x] = y; break
    case 'bool': el[x] = y === 'true'; break
    case 'style': el.style.setProperty(x,y); break
    case 'show': if (!el.open) el.showModal(); break
    case 'close': if (el.close) el.close(); else if (el.hidePopover) el.hidePopover(); break
    case 'focus': el.focus(); break
    case 'reveal': el.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'}); break
    case 'blur': el.blur(); break
    case 'click': el.click(); break
    case 'prevent': event?.preventDefault(); break
    case 'drawImage':
      el.width = +p[1]; el.height = +p[2]
      el.getContext('2d').drawImage(by(x),+y,+p[0])
      break
    case 'paint':
      el.width = +x; el.height = +y
      el.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(bytes),+x,+y),0,0)
      break
    case 'run': {
      const [keys,argument,a,b,header,capacity,ranges=0,stream=0] = p
      run({id,url:versioned(x),files:keys.split(',').map(k=>files.get(k)),symbol:y,argument,
           a:+a,b:+b,header:+header,capacity:+capacity,ranges:+ranges,stream:+stream})
      break
    }
    case 'stop': stop(); break
    case 'release': files.delete(id); break
    case 'retain': files.set(id,new File([bytes],x)); break
    case 'read': files.get(id).text().then(t=>send('read',id,t),()=>send('error',id)); break
    case 'fetch': {
      const args = [x,y,...p], pairs = []
      for (let i=0;i+1<args.length;i+=2) pairs.push([args[i],args[i+1]])
      Promise.all(pairs.map(([url,name])=>fetch(url).then(r=>r.ok?r.blob():Promise.reject())
        .then(b=>new File([b],name))))
        .then(list=>send('fetched',id,...list.flatMap(remember)),()=>send('error',id))
      break
    }
    case 'download': download(new Blob([x ?? bytes], {type:y}), id); break
    case 'binary': download(new Blob([bytes], {type:x}), id); break
    case 'store': try {localStorage.setItem(id,x)} catch {send('storageError',id)} break
    case 'notify': {
      el.textContent = x; el.hidden = false
      clearTimeout(el._hide)
      el._hide = setTimeout(()=>{ el.hidden = true }, +(y || 4000))
      break
    }
    case 'get': {
      let value
      try { value = localStorage.getItem(id) } catch {}
      send('storage',id,value ?? '')
      break
    }
    default: throw Error('Unsupported host command '+op)
  }
}
function connect(w) {
  const handle = w.ui_open()
  const cap = 1024*1024
  const out = w.blood_alloc(cap,16) >>> 0
  function dispatch(event,...values) {
    const bytes = values.at(-1) instanceof ArrayBuffer || values.at(-1) instanceof Blob ? values.pop() : null
    const input = encoder.encode(JSON.stringify(values.map(x=>String(x ?? ''))))
    const addr = w.blood_alloc(input.length,16) >>> 0
    new Uint8Array(w.memory.buffer,addr,input.length).set(input)
    const n = w.ui_event(handle,addr,input.length,out,cap)
    w.blood_free(addr,input.length)
    if (!n || n>8*1024*1024) throw Error('Invalid command buffer')
    const result = n>cap ? w.blood_alloc(n,16) >>> 0 : out
    let commands
    try {
      // Larger replies are already encoded. An empty input drains that
      // reply without replaying the original event or its side effects.
      if (n>cap && (!result || w.ui_event(handle,out,0,result,n)!==n)) throw Error('Incomplete command buffer')
      commands = JSON.parse(decoder.decode(new Uint8Array(w.memory.buffer,result,n)))
    } finally {
      if (n>cap && result) w.blood_free(result,n)
    }
    for (const c of commands) perform(c,bytes,event)
  }
  send = (...values)=>dispatch(null,...values)
  document.addEventListener('cancel',e=>send('dismiss',e.target.id),true)
  for (const kind of ['input','change','click','dblclick','submit']) {
    document.addEventListener(kind, e=>{
      const el = kind==='click' ? e.target.closest('button') : e.target
      if (!el?.id) return
      if (el.type==='file') {
        if (kind==='change') { select(el.id,el.files); el.value='' }
        return
      }
      if (kind==='submit') e.preventDefault()
      if (kind==='input' && !el.hasAttribute('data-live')) return
      const extra = el.dataset.read?.split(' ').map(key=>by(key).value) ?? []
      dispatch(e,kind,el.id,el.type==='checkbox'?el.checked:el.value,el.validity?.valid ?? true,...extra)
    })
  }
  document.addEventListener('keydown', e=>dispatch(e,'key',e.target.id,e.key,e.metaKey||e.ctrlKey,e.shiftKey,
    !!(e.target.matches('input,select,textarea') || document.querySelector('dialog[open]'))))
  document.addEventListener('dragover',e=>{ e.preventDefault(); send('drag','over') })
  document.addEventListener('dragleave',e=>{ if (!e.relatedTarget) send('drag','leave') })
  document.addEventListener('drop',e=>{
    e.preventDefault()
    send('drag','leave')
    select(document.querySelector('dialog[open]')?.id || '',e.dataTransfer.files)
  })
  for (const el of document.querySelectorAll('[data-resize]'))
    new ResizeObserver(()=>send('resize',el.id,el.clientWidth,el.clientHeight)).observe(el)
  for (const el of document.querySelectorAll('[data-wheel]'))
    el.addEventListener('wheel',e=>dispatch(e,'wheel',el.id,e.deltaY),{passive:false})
  for (const el of document.querySelectorAll('[data-pointer]')) {
    for (const kind of ['pointerdown','pointermove','pointerup','pointercancel']) {
      el.addEventListener(kind,e=>{
        if (kind==='pointerdown') el.setPointerCapture(e.pointerId)
        if (kind==='pointermove' && !el.hasPointerCapture(e.pointerId)) return
        const rect = el.getBoundingClientRect()
        dispatch(e,kind,el.id,e.pointerId,e.clientX,e.clientY,
          (e.clientX-rect.left)/rect.width,(e.clientY-rect.top)/rect.height)
      })
    }
  }
  send('init')
  const reportResize = () => {
    for (const el of document.querySelectorAll('[data-resize]'))
      send('resize',el.id,el.clientWidth,el.clientHeight)
  }
  requestAnimationFrame(()=>{ reportResize(); requestAnimationFrame(reportResize) })
  window.addEventListener('load',()=>requestAnimationFrame(reportResize))
}
const root = document.querySelector('[data-module]')
try {
  const {instance} = await WebAssembly.instantiateStreaming(fetch(root.dataset.module))
  connect(instance.exports)
} catch (e) {
  const status = document.querySelector('[role=status]')
  if (status) status.textContent = 'Could not load the application. Reload to try again.'
  console.error(e)
}
