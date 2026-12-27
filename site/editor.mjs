const $ = id => document.getElementById(id)
const on = (id, fn) => $(id).addEventListener('click', fn)
const pressed = (el, value) => el.setAttribute('aria-pressed', String(value))
const icons = {
  folder:'M3 19V5h7l2 3h9v11H3Z M3 11h18',
  layers:'m12 3 10 5-10 5L2 8Z M2 12l10 5 10-5 M2 16l10 5 10-5',
  undo:'M9 5 4 10l5 5 M4 10h10a6 6 0 0 1 0 12h-2',
  redo:'m15 5 5 5-5 5 M20 10H10a6 6 0 0 0 0 12h2',
  download:'M12 3v12m-5-5 5 5 5-5 M4 16v5h16v-5',
  spark:'m10 4 2.4 7L19 13l-6.6 2-2.4 7-2.4-7L1 13l6.6-2Z M19 2v6m-3-3h6',
  compare:'M3 5h18v14H3Z M12 2v20 M6 8v8m3-8v8',
  sliders:'M3 7h6m4 0h8M3 17h10m4 0h4 M9 5h4v4H9Z M13 15h4v4h-4Z',
  target:'M12 4a8 8 0 1 1-.01 0M12 2v5m0 10v5M2 12h5m10 0h5M12 11v2'
}
for (const el of document.querySelectorAll('[data-icon]')) {
  el.insertAdjacentHTML('afterbegin','<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+icons[el.dataset.icon]+'"/></svg>')
}

let worker, running, pending, serial = 0
const status = (text, error = false) => {
  $('status').textContent = text
  $('status').classList.toggle('error',error)
}
function lockEditor(locked) {
  document.querySelector('main').inert=locked
  document.querySelector('header').inert=locked
}
function cancel() {
  serial++
  if (running?.job.preview || pending?.job.preview) revertPreview()
  lockEditor(false)
  worker?.terminate()
  worker = null
  running = pending = null
  $('cancel').hidden = true
  status('Cancelled')
}
function pump() {
  if (running || !pending) return
  running = pending
  pending = null
  const {job, done, failed, id, label} = running
  lockEditor(job.exclusive===true)
  status(label)
  $('cancel').hidden = false
  worker ??= new Worker('/worker.mjs',{type:'module'})
  const complete = result => {
    lockEditor(false)
    running = null
    $('cancel').hidden = true
    if (id === serial) {
      if (result.error) {
        failed?.()
        status(result.error,true)
      } else {
        status('Ready')
        done(result)
      }
    }
    pump()
  }
  worker.onmessage = event => complete(event.data)
  worker.onerror = () => {
    worker.terminate()
    worker = null
    complete({error:'Engine unavailable. Reload the page and try again.'})
  }
  worker.postMessage(job)
}
function queue(job, label, done, failed) {
  pending = {job,label,done,failed,id:++serial}
  pump()
}
on('cancel',cancel)

const canvas = $('canvas')
let file, info, base, state, history = [], cursor = 0, tab = 'light'
let view = 'edited', zoom = 1, pan = [0,0], point, displayed
function revertPreview(){
  if(!displayed)return
  state=structuredClone(displayed.state)
  cursor=displayed.cursor
  history=displayed.history.slice()
  view=displayed.view
  pressed($('screen'),view==='screen')
  pressed($('before'),view==='original')
  sync()
}
const defaults = meta => [meta[5],meta[6],0,0,1,0,0,0.5,0,1,0,0.25,0.5,0.75]
const autoTone = meta => [meta[7],meta[8],0,meta[9],1,0,0,0.5,0,1,0,0.25,0.5,0.75]
const blank = meta => ({steps:[],tone:defaults(meta)})
const stem = () => file.name.replace(/\.[^.]+$/,'')
const pipeline = () => state.steps.map(s => (s.on ? '' : '#~ ') + s.op).join('\n')
function recipe(source) {
  if (source === 'original') return ''
  const steps = pipeline()
  if (source === 'pipeline') return steps
  return steps+'\n'+(source === 'screen' ? 'auto' : 'develop='+state.tone.join(','))
}
function raster(target, {meta,bytes}) {
  const [w,h] = meta
  target.width = w
  target.height = h
  target.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(bytes),w,h),0,0)
}
function histogram(bytes) {
  const g = $('hist').getContext('2d')
  const bins = Array.from({length:3}, () => new Uint32Array(128))
  const data = new Uint8Array(bytes)
  const stride = 4*Math.max(1,Math.floor(data.length/1000000))
  for (let i=0;i<data.length;i+=stride) for(let j=0;j<3;j++) bins[j][data[i+j]>>1]++
  g.clearRect(0,0,640,196)
  g.strokeStyle = '#303542'
  for(let x=160;x<640;x+=160) {g.beginPath(); g.moveTo(x,14); g.lineTo(x,157); g.stroke()}
  const max = Math.sqrt(Math.max(1,...bins.flatMap(b=>Array.from(b.slice(1,-1)))))
  g.lineWidth = 2.5
  bins.forEach((b,j)=>{
    g.strokeStyle = ['#ff6c7d','#52e3bd','#87a2ff'][j]
    g.beginPath()
    b.forEach((n,x)=>g.lineTo(12+x*4.85,155-137*Math.min(1,Math.sqrt(n)/max)))
    g.stroke()
    g.lineTo(628,155); g.lineTo(12,155); g.fillStyle=g.strokeStyle+'18'; g.fill()
  })
  g.fillStyle='#a6abba'; g.font='20px monospace'
  g.fillText('0',12,184); g.fillText('128',302,184); g.fillText('255',591,184)
}
function table(id, names, data) {
  $(id).replaceChildren()
  names.forEach((name,i)=>{
    const dt=document.createElement('dt'), dd=document.createElement('dd')
    dt.textContent=name; dd.textContent=Number(data[i].toPrecision(6))
    $(id).append(dt,dd)
  })
}
function show(result) {
  displayed={state:structuredClone(state),cursor,history:history.slice(),view}
  info=result.meta
  raster(canvas,result)
  histogram(result.bytes)
  table('stats',['Mean','Std. deviation'],info.slice(3,5))
  $('dimensions').textContent=info[0]+' × '+info[1]+'  ·  '+(info[2]===3?'RGB':'Mono')
  $('export').disabled=false
  layout()
  if (view!=='edited') status(view==='screen'?'Automatic display stretch':'Original image')
}
function render() {
  if (!file) return
  point=null
  $('target').hidden=true
  $('readings').replaceChildren()
  pressed($('screen'),view==='screen')
  pressed($('before'),view==='original')
  queue({files:[file],recipe:recipe(view),pixels:base[0]*base[1],preview:true},'Developing…',show,revertPreview)
}
function openFile(next, sample=false) {
  if(running)cancel()
  queue({files:[next],mode:0,exclusive:true},'Reading image…',({meta})=>{
    const linear = /\.(fit|fits|fts)$/i.test(next.name)
    const stretch = linear && $('stretchPref').checked
    queue({files:[next],exclusive:true,recipe:stretch?'auto':'',pixels:meta[0]*meta[1]},'Preparing preview…', result=>{
      file=next; base=meta; state=blank(base)
      history=[structuredClone(state)]; cursor=0
      view=stretch?'screen':'edited'
      pressed($('screen'),stretch);pressed($('before'),false)
      $('credit').hidden=!sample
      $('title').textContent=sample?'M42 · Orion Nebula':next.name
      $('title').title=next.name
      zoom=1; pan=[0,0]; point=null
      $('readings').replaceChildren()
      switchTab('light')
      sync()
      show(result)
    })
  })
}
function record() {
  if(JSON.stringify(state)===JSON.stringify(history[cursor])) return
  history.splice(cursor+1)
  history.push(structuredClone(state))
  if(history.length>64) history.shift()
  cursor=history.length-1
}
function edit(fn,commit=true) {
  if(!file) return
  fn()
  view='edited'
  if(commit) record()
  sync()
  render()
}
function restore(delta) {
  if(!history[cursor+delta]) return
  cursor+=delta
  state=structuredClone(history[cursor])
  view='edited';sync();render()
}
on('undo',()=>restore(-1));on('redo',()=>restore(1))
on('before',()=>{view=view==='original'?'edited':'original';render()})
on('screen',()=>{view=view==='screen'?'edited':'screen';render()})
on('auto',()=>edit(()=>{state.tone=autoTone(view==='original'?base:info)}))
on('reset',()=>edit(()=>{state.tone=defaults(base)}))
const controls = []
function slider(i,title,min,max,step,extra=false) {
  const row = document.createElement('div')
  row.className='control'
  row.innerHTML='<label>'+title+'<input type="number" aria-label="'+title+' value"></label><input type="range" aria-label="'+title+'">'
  const [number,range]=row.querySelectorAll('input')
  $(extra?'curves':'sliders').append(row)
  range.oninput=()=>edit(()=>{state.tone[i]=+range.value},false)
  range.onchange=()=>edit(()=>{state.tone[i]=+range.value})
  range.ondblclick=()=>edit(()=>{state.tone[i]=defaults(base)[i]})
  number.onchange=()=>{
    if(!number.value || !number.checkValidity()) {sync();return}
    edit(()=>{state.tone[i]=+number.value})
  }
  number.onkeydown=e=>{if(e.key==='Enter') number.blur()}
  controls.push(()=>{
    const v=state.tone[i]
    if(i<2) {
      const span=base[6]-base[5]
      min=base[5]-span*0.1;max=base[6]+span*0.1;step=span/5000
      if(i===0) max=state.tone[1]-step
      else min=state.tone[0]+step
    }
    range.min=min;range.max=max;range.step=step;range.value=v
    number.min=Math.min(min,v);number.max=Math.max(max,v);number.step='any'
    number.value=Number(v.toPrecision(7))
    range.style.setProperty('--pct',Math.max(0,Math.min(100,(v-min)/(max-min)*100))+'%')
  })
}
slider(2,'Exposure · EV',-5,5,.01)
slider(0,'Black point');slider(1,'White point')
slider(7,'Midtones',.001,.999,.001)
slider(3,'Asinh stretch',0,200,.1)
slider(4,'Saturation',0,2,.01)
slider(5,'Warmth',-1,1,.01)
slider(11,'Shadows',0,1,.01,true);slider(12,'Midrange',0,1,.01,true);slider(13,'Highlights',0,1,.01,true)
slider(8,'Strength',0,100,.1,true);slider(9,'Shape',-10,10,.1,true);slider(10,'Symmetry',0,1,.01,true)
function button(name,fn) {
  const b=document.createElement('button')
  b.type='button'; b.textContent=name;b.onclick=fn
  return b
}
;['RGB','R','G','B'].forEach((name,i)=>$('channels').append(button(name,()=>edit(()=>{state.tone[6]=i}))))
function sync() {
  $('undo').disabled=cursor===0
  $('redo').disabled=cursor===history.length-1
  controls.forEach(update=>update())
  Array.from($('channels').children).forEach((el,i)=>pressed(el,state.tone[6]===i))
  processPanel()
}
function switchTab(name) {
  tab=name
  $('target').hidden=tab!=='measure' || !point
  for(const b of $('tabs').children){
    const active=b.dataset.tab===tab
    $(b.dataset.tab).hidden=!active
    pressed(b,active)
  }
  document.querySelector('.scroll').scrollTop=0
  if(tab==='measure' && view==='original'){view='edited';render()}
  layout()
}
for(const b of $('tabs').children)b.onclick=()=>switchTab(b.dataset.tab)
const tools = {
  background:['Remove gradient'], scnr:['Reduce green'],mono:['Monochrome'],
  median:['Median denoise'],sharpen:['Sharpen'],blur:['Blur'],
  deconv:['Deconvolution','Iterations · 1 to 50','3'],
  wavelet:['Wavelets','Band gains · finest first','0.4,1.1,1.2'],
  debayer:['Debayer','Pattern · RGGB, GRBG, GBRG or BGGR','RGGB'],
  crop:['Crop','Left, top, width, height','0,0,512,512'],
  bin:['Bin pixels','Factor','2'],invert:['Invert'],red:['Red plane'],green:['Green plane'],blue:['Blue plane']
}
const key = s=>s.op.split('=')[0]
const index = name=>state.steps.findIndex(s=>key(s)===name)
const enabled = name=>state.steps[index(name)]?.on ?? false
for(const [op,[label]] of Object.entries(tools)) $('tool').add(new Option(label,op))
let editing=-1
function params(value) {
  const [,title,fallback]=tools[$('tool').value]
  $('paramLabel').hidden=!title
  $('paramLabel').firstElementChild.textContent=title||''
  $('param').value=value??fallback??''
}
$('tool').onchange=()=>{editing=-1;$('add').textContent='Add';params()}
function setTool(name,op){
  const i=index(name)
  if(i<0){if(op)state.steps.push({op,on:true})}
  else if(op)state.steps[i]={op,on:true}
  else state.steps.splice(i,1)
}
on('add',()=>edit(()=>{
  const name=$('tool').value
  const op=name+(tools[name][1]?'='+$('param').value.trim():'')
  if(op.includes('\n')) return
  if(editing>=0)state.steps[editing]={op,on:true}
  else setTool(name,op)
}))
for(const n of [0,90,180,270]) $('angles').append(button(n+'°',()=>edit(()=>setTool('rotate',n?'rotate='+n:null))))
for(const name of ['mirror','flip']) on(name,()=>edit(()=>setTool(name,enabled(name)?null:name)))
function processPanel(){
  editing=-1;$('add').textContent='Add'
  const angle=enabled('rotate')?Number(state.steps[index('rotate')].op.split('=')[1]||90):0
  Array.from($('angles').children).forEach((el,i)=>pressed(el,angle===i*90))
  for(const name of ['mirror','flip'])pressed($(name),enabled(name))
  $('steps').replaceChildren()
  state.steps.forEach((s,i)=>{
    const row=document.createElement('div')
    const toggle=document.createElement('input')
    toggle.type='checkbox';toggle.checked=s.on;toggle.setAttribute('aria-label','Enable '+s.op)
    toggle.onchange=()=>edit(()=>{s.on=toggle.checked})
    const name=key(s), parts=s.op.split('=')
    const label=(tools[name]?.[0]||({rotate:'Rotation',mirror:'Flip horizontal',flip:'Flip vertical'})[name]||name)+(name==='rotate'?' · '+(parts[1]||90)+'°':parts.length>1?' · '+parts[1]:'')
    const text=document.createElement('span')
    text.textContent=label;text.title=s.op
    row.append(toggle,text)
    if(tools[name]?.[1])row.append(button('Edit',()=>{
      editing=i;$('tool').value=name;params(parts[1]);$('add').textContent='Update';$('param').focus()
    }))
    for(const [delta,mark] of [[-1,'↑'],[1,'↓'],[0,'×']]){
      if(!state.steps[i+delta])continue
      const b=button(mark,()=>edit(()=>{
        state.steps.splice(i,1)
        if(delta)state.steps.splice(i+delta,0,s)
      }))
      b.setAttribute('aria-label',({0:'Remove',1:'Move down','-1':'Move up'})[delta]+' '+label)
      row.append(b)
    }
    $('steps').append(row)
  })
}
function download(blob,name) {
  const a=document.createElement('a')
  a.href=URL.createObjectURL(blob);a.download=name
  document.body.append(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(a.href),60000)
}
on('save',()=>{if(file)download(new Blob(['# Blood Moon web\n'+recipe('edited')+'\n'],{type:'text/plain'}),stem()+'.txt')})
on('load',()=>$('recipe').click())
$('recipe').onchange=async e=>{
  const [f]=e.target.files;e.target.value=''
  if(!file||!f)return
  try{
    if(f.size>32768)throw Error('Choose a recipe under 32 KiB.')
    const next=blank(base)
    let developed=false
    for(let line of (await f.text()).split(/\r?\n/)){
      line=line.trim()
      if(!line||(line.startsWith('#')&&!line.startsWith('#~ ')))continue
      if(developed)throw Error('Develop must be the last operation.')
      if(line.startsWith('develop=')){
        const values=line.slice(8).split(',').map(Number)
        if(values.length!==14||!values.every(Number.isFinite))throw Error('Invalid tone values.')
        next.tone=values;developed=true
      }else{
        const op=line.replace(/^#~ /,'')
        if(!op||/^(bias|dark|flat|add|sub|mul|div|max|min)=/.test(op))throw Error('Use the Mac app for recipes with external files.')
        next.steps.push({op,on:op===line})
      }
    }
    edit(()=>{state=next})
  }catch(err){status(err.message,true)}
}
function layout(){
  const viewport=$('viewport'), photo=$('photo')
  const ratio=Math.min((viewport.clientWidth-12)/canvas.width,(viewport.clientHeight-2)/canvas.height)*zoom
  const w=canvas.width*ratio,h=canvas.height*ratio
  const clamp=(n,max)=>Math.max(-max,Math.min(max,n))
  pan=[clamp(pan[0],Math.max(0,(w-viewport.clientWidth)/2)),clamp(pan[1],Math.max(0,(h-viewport.clientHeight)/2))]
  photo.style.width=w+'px';photo.style.height=h+'px'
  photo.style.transform='translate('+pan[0]+'px,'+pan[1]+'px)'
  $('fit').textContent=zoom===1?'Fit':Math.round(zoom*100)+'%'
  canvas.style.cursor=tab==='measure'?'crosshair':zoom>1?'grab':'zoom-in'
}
new ResizeObserver(layout).observe($('viewport'))
function magnify(factor){zoom=Math.max(1,Math.min(16,zoom*factor));layout()}
on('fit',()=>magnify(0));on('minus',()=>magnify(1/1.5));on('plus',()=>magnify(1.5))
$('viewport').onwheel=e=>{e.preventDefault();magnify(Math.exp(-e.deltaY*.002))}
let drag, pinch
const fingers=new Map()
function spacing(){
  const [a,b]=fingers.values()
  return Math.hypot(a[0]-b[0],a[1]-b[1])
}
canvas.onpointerdown=e=>{
  if(!file)return
  canvas.setPointerCapture(e.pointerId)
  fingers.set(e.pointerId,[e.clientX,e.clientY])
  if(fingers.size>1){
    drag=null
    pinch=Math.max(1,spacing())
  }else drag=[e.clientX,e.clientY,...pan]
}
canvas.onpointermove=e=>{
  if(!fingers.has(e.pointerId))return
  fingers.set(e.pointerId,[e.clientX,e.clientY])
  if(fingers.size>1){
    const distance=Math.max(1,spacing())
    magnify(distance/pinch)
    pinch=distance
    return
  }
  if(!drag)return
  pan=[drag[2]+e.clientX-drag[0],drag[3]+e.clientY-drag[1]]
  layout()
}
canvas.onpointercancel=e=>{fingers.delete(e.pointerId);drag=null}
canvas.onpointerup=e=>{
  fingers.delete(e.pointerId)
  if(!drag)return
  const moved=Math.hypot(e.clientX-drag[0],e.clientY-drag[1])>4
  drag=null
  if(moved)return
  if(tab!=='measure'){magnify(zoom===1?2:0);return}
  if(view==='original'){status('Turn off Before to measure the processed frame.',true);return}
  const rect=canvas.getBoundingClientRect()
  point=[Math.floor((e.clientX-rect.left)*canvas.width/rect.width),Math.floor((e.clientY-rect.top)*canvas.height/rect.height)]
  measure()
}
function measure(){
  if(!point || !$('radius').checkValidity())return
  const [x,y]=point,r=+$('radius').value
  Object.assign($('target').style,{left:x/canvas.width*100+'%',top:y/canvas.height*100+'%',width:200*r/canvas.width+'%',height:200*r/canvas.height+'%'})
  $('target').hidden=false
  $('readings').replaceChildren()
  queue({files:[file],recipe:pipeline(),mode:6,options:[x,y,r].join(',')},'Measuring…',({meta})=>{
    table('readings',['Center X','Center Y','Flux','Sky','FWHM · px','Instrumental mag'],meta)
  })
}
$('radius').onchange=measure
const types={2:['png','image/png'],3:['jpg','image/jpeg'],4:['fits','application/fits'],5:['tif','image/tiff']}
function hint(){
  const fmt=$('format').value
  $('qualityBox').hidden=fmt!=='3'
  $('exportHint').textContent=+fmt<4?'Samples outside 0–1 are clipped. Use Edited image or Screen stretch for a display copy.':'Choose Pipeline or Original samples to preserve linear values.'
}
$('format').onchange=hint
on('export',()=>{
  if(!file || running?.job.exclusive)return
  $('filename').value=stem()+'-developed'
  $('source').value=view==='screen'?'screen':'edited'
  hint();$('output').showModal()
})
$('exportForm').onsubmit=e=>{
  e.preventDefault()
  const mode=+$('format').value
  const [ext,mime]=types[mode]
  const name=($('filename').value.trim().replace(/\.(fits?|fts|tiff?|png|jpe?g)$/i,'').replace(/[\\/]/g,'-')||'bloodmoon')+'.'+ext
  const source=$('source').value
  $('output').close()
  queue({files:[file],exclusive:true,recipe:recipe(source),mode,quality:+$('quality').value,pixels:base[0]*base[1]},'Exporting…',({bytes})=>{
    download(new Blob([bytes],{type:mime}),name)
    status('Downloaded '+name)
  })
}
document.querySelectorAll('.close').forEach(b=>b.onclick=()=>b.closest('dialog').close())

let frames=[],selected=0
function review(){
  if(!$('review').open)$('review').showModal()
  $('rows').replaceChildren()
  frames.forEach((f,i)=>{
    const row=document.createElement('div')
    const check=document.createElement('input')
    check.type='checkbox';check.checked=f.on
    check.setAttribute('aria-label','Include '+f.file.name)
    check.onchange=()=>{f.on=check.checked;count()}
    const pick=button(f.file.name,()=>{selected=i;review()})
    pick.title=f.file.name;pressed(pick,i===selected)
    const remove=button('×',()=>{frames.splice(i,1);selected=Math.min(selected,frames.length-1);review()})
    remove.setAttribute('aria-label','Remove '+f.file.name)
    row.append(check,pick,remove);$('rows').append(row)
  })
  count()
  $('preview').width=1;$('preview').height=1
  if(frames[selected]){
    queue({files:[frames[selected].file],recipe:'auto'},'Previewing frame…',r=>raster($('preview'),r),()=>{
      $('stackError').textContent='Cannot preview this frame. Check its format and size.'
    })
  }
}
function count(){
  const n=frames.filter(f=>f.on).length
  $('integrate').disabled=n<2
  $('integrate').textContent=n<2?'Include at least 2 frames':'Stack '+n+' frames'
  $('stackError').textContent=''
}
function addFiles(files){
  for(const f of files){
    if(!frames.some(x=>x.file.name===f.name && x.file.size===f.size && x.file.lastModified===f.lastModified))frames.push({on:true,file:f})
  }
  selected=0;review()
}
on('stack',review);on('choose',()=>$('multi').click())
on('clear',()=>{frames=[];review()})
on('integrate',()=>{
  const files=frames.filter(f=>f.on).map(f=>f.file)
  $('review').close()
  queue({files,exclusive:true,mode:4,options:$('method').value+','+$('align').value},'Stacking '+files.length+' frames…',({bytes})=>{
    openFile(new File([bytes],'stack-'+files.length+'.fits'))
  })
})
on('open',()=>$('pick').click())
$('pick').onchange=e=>{const [f]=e.target.files;e.target.value='';if(f)openFile(f)}
$('multi').onchange=e=>{addFiles(e.target.files);e.target.value=''}
document.ondragover=e=>{e.preventDefault();$('drop').hidden=false}
document.ondragleave=e=>{if(!e.relatedTarget)$('drop').hidden=true}
document.ondrop=e=>{
  e.preventDefault();$('drop').hidden=true
  if(running?.job.exclusive)return
  const files=e.dataTransfer.files
  if(!files.length)return
  if(files.length>1||$('review').open)addFiles(files)
  else openFile(files[0])
}
document.onkeydown=e=>{
  if(running?.job.exclusive||document.querySelector('dialog[open]')||e.target.matches('input,select'))return
  const key=e.key.toLowerCase(), mod=e.ctrlKey||e.metaKey
  if(mod && ['z','s','o'].includes(key)){
    e.preventDefault()
    $(key==='z'?(e.shiftKey?'redo':'undo'):key==='s'?'export':'open').click()
  } else if(!mod && key==='b')$('before').click()
}
async function sample(){
  const at=serial
  try{
    const response=await fetch('/orion.jpg')
    if(!response.ok)throw Error()
    const blob=await response.blob()
    if(at===serial)openFile(new File([blob],'Orion.jpg'),true)
  }catch{if(at===serial)status('Sample unavailable. Open a local file or reload.',true)}
}
try{$('stretchPref').checked=localStorage.getItem('autoFits')!=='off'}catch{}
$('stretchPref').onchange=()=>{
  try{localStorage.setItem('autoFits',$('stretchPref').checked?'on':'off')}catch{}
}
on('sample',sample)
sample()
